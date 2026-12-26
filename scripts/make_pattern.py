"""Generate a GarmentCode pattern from a body YAML and a design preset."""
import argparse
from pathlib import Path

import yaml


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body", required=True, type=Path)
    parser.add_argument("--design", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    # Optional environment with the original GarmentCode checkout on PYTHONPATH.
    from assets.bodies.body_params import BodyParameters
    from assets.garment_programs.meta_garment import MetaGarment

    values = yaml.safe_load(args.body.read_text())["body"]
    missing = [key for key, value in values.items() if value is None]
    if missing:
        parser.error("Missing measurements: " + ", ".join(missing))
    body = BodyParameters(args.body)
    design = yaml.safe_load(args.design.read_text())["design"]
    garment = MetaGarment(args.design.stem, body, design)
    if garment.is_self_intersecting():
        parser.error("The design produced self-intersecting panels")
    folder = garment.assembly().serialize(
        args.output, with_3d=False, with_text=False, view_ids=False, with_printable=True
    )
    body.save(folder)
    (Path(folder) / "design_params.yaml").write_text(yaml.safe_dump({"design": design}))
    print(folder)


if __name__ == "__main__":
    main()
