"""Simulate one GarmentCode pattern and export it in metres for the viewer."""
import argparse
import json
import os
from pathlib import Path
from time import perf_counter

import numpy as np
import trimesh
import yaml


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pattern", type=Path)
    parser.add_argument("--body", choices=["mean_all", "f_smpl_average_A40"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--garmentcode", type=Path, default=Path("data/m10/GarmentCode"))
    parser.add_argument("--spacing-cm", type=float, default=1.0)
    args = parser.parse_args()
    pattern, output = args.pattern.resolve(), args.output.resolve()
    # Upstream resolves body meshes, segmentation, textures and system.json against its root.
    os.chdir(args.garmentcode.resolve())
    from pygarment.meshgen.boxmeshgen import BoxMesh
    from pygarment.meshgen.garment import Cloth
    from pygarment.meshgen.sim_config import PathCofig, SimConfig
    import warp as wp

    wp.init()
    name = pattern.stem.removesuffix("_specification")
    paths = PathCofig(pattern.parent, output, name, body_name=args.body, smpl_body=args.body.startswith("f_smpl"))
    props = yaml.safe_load(Path("assets/Sim_props/default_sim_props.yaml").read_text())
    config = SimConfig(props["sim"]["config"])
    config.resolution_scale = args.spacing_cm
    mesh = BoxMesh(pattern, config.resolution_scale)
    mesh.load()
    mesh.serialize(paths, store_panels=False, uv_config=props["render"]["config"]["uv_texture"])
    start = perf_counter()
    cloth = Cloth(name, config, paths)
    equilibrium = False
    for frame in range(config.max_sim_steps):
        cloth.frame = frame
        # CPU numpy views share Warp memory. Snapshot before advancing the state.
        previous = np.array(cloth.current_verts, copy=True)
        cloth.run_frame()
        if not np.isfinite(cloth.current_verts).all():
            raise ValueError(f"Non-finite vertices at frame {frame}")
        cloth.last_verts = previous
        if frame >= max(config.zero_gravity_steps, config.min_sim_steps) and cloth.is_static()[0]:
            equilibrium = True
            break
        if perf_counter() - start > config.max_sim_time:
            break
    seconds = perf_counter() - start
    cloth.save_frame()
    report = {"body": args.body, "device": str(wp.get_device()), "frames": frame + 1,
              "equilibrium": equilibrium, "seconds": seconds,
              "body_intersections": int(cloth.count_body_intersections()),
              "self_intersections": int(cloth.count_self_intersections())}
    (paths.out_el / "simulation.json").write_text(json.dumps(report, indent=2))
    garment = trimesh.load(paths.g_sim, force="mesh", process=False)
    garment.apply_scale(0.01)
    garment.export(paths.g_sim_glb)
    print(report)


if __name__ == "__main__":
    main()
