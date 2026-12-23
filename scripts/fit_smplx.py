"""Fit SMPL-X shape coefficients to the same trunk targets used by the Anny experiment."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull
import smplx
import torch
import trimesh
import yaml


def section_cm(mesh, y, *, thigh=False):
    section = mesh.section(plane_normal=[0, 1, 0], plane_origin=[0, y, 0])
    if section is None:
        raise ValueError(f"No mesh section at y={y:.3f} m")
    # Use one closed contour per limb. A hull bridges shallow anatomical grooves like a tape.
    paths = [line[:, [0, 2]] for line in section.discrete if len(line) > 3]
    if thigh:
        paths = [line for line in paths if line[:, 0].min() > 0]
    else:
        paths = [line for line in paths if line[:, 0].min() < 0 < line[:, 0].max()]
    if not paths:
        raise ValueError(f"No {'right leg' if thigh else 'trunk'} contour at y={y:.3f} m")
    return max(ConvexHull(line).area for line in paths) * 100


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("body", type=Path)
    parser.add_argument("--models", required=True, help="Local licensed SMPL-X model directory")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--gender", choices=["neutral", "female", "male"], default="neutral")
    args = parser.parse_args()
    target = yaml.safe_load(args.body.read_text())["body"]
    fields = ("height", "bust", "waist", "hips", "underbust", "leg_circ", "head_l", "waist_line", "hips_line", "crotch_hip_diff")
    if any(not isinstance(target.get(key), (int, float)) or target[key] <= 0 for key in fields):
        parser.error("Incomplete body measurements")
    model = smplx.create(args.models, model_type="smplx", gender=args.gender, ext="npz", num_betas=10)
    waist = (target["height"] - target["head_l"] - target["waist_line"]) / target["height"]
    hip = waist - target["hips_line"] / target["height"]
    # Waist/hip levels are estimates from tape landmarks. Chest and underbust use distinct bands.
    neck = 1 - target["head_l"] / target["height"]

    def evaluate(beta, held_out=False):
        with torch.no_grad():
            output = model(betas=torch.from_numpy(beta.astype("float32"))[None])
        mesh = trimesh.Trimesh(output.vertices[0].numpy(), model.faces, process=False)
        foot, top = mesh.bounds[:, 1]
        height = top - foot
        def at(level):
            return section_cm(mesh, foot + level * height)
        values = {"height": height * 100, "waist": at(waist), "hips": at(hip),
                  "bust": max(at(t) for t in np.linspace(waist + .45 * (neck - waist), waist + .7 * (neck - waist), 4))}
        if held_out:
            values["underbust"] = at(waist + .35 * (neck - waist))
            level = hip - target["crotch_hip_diff"] / target["height"] - .04
            values["leg_circ"] = section_cm(mesh, foot + level * height, thigh=True)
        return mesh, values

    def residual(beta):
        _, values = evaluate(beta)
        return np.r_[[v - target[k] for k, v in values.items()], beta * .5]

    # Fixed finite differences avoid a zero Jacobian when float64 optimizer steps reach the float32 model.
    def jacobian(beta):
        step = 0.02
        return np.column_stack([(residual(beta + d) - residual(beta - d)) / (2 * step)
                                for d in np.eye(10) * step])

    fitted = least_squares(residual, np.zeros(10), jac=jacobian, bounds=(-3, 3), max_nfev=100)
    mesh, values = evaluate(fitted.x, held_out=True)
    args.output.mkdir(parents=True, exist_ok=True)
    mesh.export(args.output / "body.obj")
    report = {"betas": fitted.x.tolist(), "gender": args.gender,
              "measurements": {k: {"measured_cm": v, "target_cm": target[k], "held_out": k in {"leg_circ", "underbust"}}
                               for k, v in values.items()}}
    (args.output / "fit.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
