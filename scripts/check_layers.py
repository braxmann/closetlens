"""Check two simulated garment meshes for triangle intersections in shared scene coordinates."""
import argparse
import json

import trimesh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inner", help="Draped shirt in metres")
    parser.add_argument("outer", help="Draped jacket in the same frame and units")
    args = parser.parse_args()
    inner = trimesh.load(args.inner, force="mesh", process=False)
    outer = trimesh.load(args.outer, force="mesh", process=False)
    if not len(inner.faces) or not len(outer.faces):
        parser.error("Both garments must contain triangles")
    manager = trimesh.collision.CollisionManager()
    manager.add_object("shirt", inner)
    collides, contacts = manager.in_collision_single(outer, return_data=True)
    print(json.dumps({"intersections_detected": bool(collides), "reported_contacts": len(contacts)}))
    raise SystemExit(int(collides))


if __name__ == "__main__":
    main()
