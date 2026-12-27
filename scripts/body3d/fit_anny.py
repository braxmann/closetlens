"""Fit Anny to a GarmentCode body file and report errors on unused measurements."""
import argparse
import json
from pathlib import Path

import torch
import yaml
from clad_body.load.anny import load_anny_from_params
from clad_body.measure.anny import measure_grad

FIT = {"height_cm": "height", "bust_cm": "bust", "waist_cm": "waist", "hip_cm": "hips"}
CHECK = {"underbust_cm": "underbust", "thigh_cm": "leg_circ"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("body", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    target = yaml.safe_load(args.body.read_text())["body"]
    for field in [*FIT.values(), *CHECK.values()]:
        if not isinstance(target.get(field), (int, float)) or target[field] <= 0:
            parser.error(f"Missing positive measurement: {field}")

    # At the central blendshape knot the weight and muscle gradients can be zero.
    params = dict(height=0.51, weight=0.51, muscle=0.49, proportions=0.51)
    body = load_anny_from_params(params, requires_grad=True)
    variables = list(body.phenotype_kwargs.values())
    optimizer = torch.optim.Adam(variables, lr=0.025)
    for _ in range(80):
        measured = measure_grad(body, only=list(FIT))
        loss = sum((measured[k] - target[v]).square() for k, v in FIT.items())
        loss += sum((x - 0.5).square().sum() for x in variables)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        with torch.no_grad():
            for value in variables:
                value.clamp_(0, 1)
    fitted = {k: v.detach().item() for k, v in body.phenotype_kwargs.items()}
    result = load_anny_from_params(fitted)
    with torch.no_grad():
        measured = measure_grad(result, only=[*FIT, *CHECK])
    rows = {k: {"target_cm": target[v], "measured_cm": measured[k].item(), "held_out": k in CHECK}
            for k, v in (FIT | CHECK).items()}
    args.output.mkdir(parents=True, exist_ok=True)
    result.mesh.export(args.output / "body.obj")
    report = json.dumps({"parameters": fitted, "measurements": rows}, indent=2)
    (args.output / "fit.json").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
