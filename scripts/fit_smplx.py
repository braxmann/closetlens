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

# SMPL-X joints from the shoulders to the fingers. In the T-pose the arms are at chest height.
ARM_JOINTS = [*range(16, 22), *range(25, 55)]


def without_arms(faces, joint_of_vertex):
    """The faces that have no vertex moved mainly by an arm joint."""
    return faces[~np.isin(joint_of_vertex, ARM_JOINTS)[faces].any(axis=1)]


def section_cm(mesh, y, *, thigh=False):
    section = mesh.section(plane_normal=[0, 1, 0], plane_origin=[0, y, 0])
    if section is None:
        raise ValueError(f"No mesh section at y={y:.3f} m")
    # A hull bridges shallow anatomical grooves like a tape.
    if thigh:
        # One closed contour per leg.
        paths = [line[:, [0, 2]] for line in section.discrete if len(line) > 3 and line[:, 0].min() > 0]
    else:
        # Without arms the contour is open at the armpits, so take all points instead of closed paths.
        paths = [section.vertices[:, [0, 2]]]
    if not paths:
        raise ValueError(f"No right leg contour at y={y:.3f} m")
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
    trunk_faces = without_arms(np.asarray(model.faces, dtype=int), model.lbs_weights.argmax(dim=1).numpy())
    waist = (target["height"] - target["head_l"] - target["waist_line"]) / target["height"]
    hip = waist - target["hips_line"] / target["height"]
    # Waist/hip levels are estimates from tape landmarks. Chest and underbust use distinct bands.
    # On the GarmentCode reference bodies the bust lies at 0.4 to 0.5 between waist and neck; from 0.6 on
    # the section runs through the armpits and is far too large.
    neck = 1 - target["head_l"] / target["height"]

    def evaluate(beta, held_out=False):
        with torch.no_grad():
            output = model(betas=torch.from_numpy(beta.astype("float32"))[None])
        mesh = trimesh.Trimesh(output.vertices[0].numpy(), model.faces, process=False)
        trunk = trimesh.Trimesh(mesh.vertices, trunk_faces, process=False)
        foot, top = mesh.bounds[:, 1]
        height = top - foot
        def at(level):
            return section_cm(trunk, foot + level * height)
        values = {"height": height * 100, "waist": at(waist), "hips": at(hip),
                  "bust": max(at(t) for t in np.linspace(waist + .4 * (neck - waist), waist + .5 * (neck - waist), 3))}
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
