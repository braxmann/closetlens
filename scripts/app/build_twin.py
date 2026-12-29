"""Build the model file of the digital twin. Needs Anny (pip install anny==0.6.2) and about two minutes.

Two sources: the BodyM dataset (height, weight and girths of 2,505 people, measured in a 3D scanner) says which
measurements belong to a height and weight. Random bodies from Anny say what a body with these measurements looks like.

BodyM is licensed for non-commercial use (CC BY-NC 4.0), so the result stays under data/ and out of the repo.
https://registry.opendata.aws/bodym/ - https://github.com/naver/anny
"""
import argparse
import base64
import json
import urllib.request
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd

from wardrobe.twin import statistics
from wardrobe.twin.shape import ShapeModel, learn_shape, place_tape

BODYM = "https://amazon-bodym.s3.amazonaws.com"
# Our name -> column in BodyM. Order as in Tape.measure(), which has the height in front.
MEASURES = {
    "chest": "chest", "waist": "waist", "hip": "hip", "thigh": "thigh", "calf": "calf", "bicep": "bicep",
    "inseam": "leg-length", "shoulders": "shoulder-breadth",
}
SEXES = {"male": 0.0, "female": 1.0}  # Anny's gender value
BATCHES, BATCH = 20, 60


def load_people(folder: Path, part: str) -> pd.DataFrame:
    tables = []
    for name in ("hwg_metadata", "measurements"):
        path = folder / part / f"{name}.csv"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(f"{BODYM}/{part}/{name}.csv", timeout=60) as response:
                path.write_bytes(response.read())
        tables.append(pd.read_csv(path))
    return tables[0].merge(tables[1], on="subject_id")


def random_bodies(sex: float) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    """Bodies of all kinds of adults in Anny's resting pose: (vertices, faces, average joint positions)."""
    import anny
    import torch

    torch.manual_seed(0)
    controls = [name for name in anny.Anny(local_changes="default").local_change_labels if name.startswith("measure-")]
    model = anny.Anny(local_changes=controls).to(torch.float32)

    def uniform(low, high):
        return torch.rand(BATCH) * (high - low) + low

    vertices, joints = [], []
    for _ in range(BATCHES):
        with torch.no_grad():
            output = model(
                pose_parameters=torch.eye(4).expand(BATCH, model.bone_count, 4, 4),
                phenotype_kwargs={
                    "gender": torch.full((BATCH,), sex), "age": uniform(0.62, 0.8), "muscle": uniform(0.2, 0.8),
                    "weight": uniform(0.1, 0.95), "height": uniform(0.13, 0.59), "proportions": uniform(0.3, 0.8),
                },
                local_changes_kwargs={name: (torch.randn(BATCH) * 0.35).clamp(-1, 1) for name in controls},
            )
        vertices.append(output["rest_vertices"].numpy())
        joints.append(output["rest_bone_heads"].numpy())
    vertices, joints = np.concatenate(vertices).astype(np.float64), np.concatenate(joints).astype(np.float64)
    # Feet on the floor and the pelvis above the origin.
    root = joints[:, [model.bone_labels.index("root")]] * [1, 1, 0]
    origin = root + vertices.min(axis=1, keepdims=True) * [0, 0, 1]
    vertices, joints = vertices - origin, (joints - origin).mean(axis=0)
    return vertices, model.faces.numpy(), dict(zip(model.bone_labels, joints))


def distance_to_chain(points, *corners) -> np.ndarray:
    """Distance of each point to a line through the corners, for example shoulder, elbow, wrist."""
    distances = []
    for start, end in pairwise(corners):
        along = np.clip((points - start) @ (end - start) / np.sum((end - start) ** 2), 0, 1)
        distances.append(np.linalg.norm(points - start - along[:, None] * (end - start), axis=1))
    return np.min(distances, axis=0)


def clothes(shape: ShapeModel, joints: dict[str, np.ndarray]) -> np.ndarray:
    """0 skin, 1 shirt, 2 shorts for every vertex, so the figure is dressed."""
    points = np.abs(shape.mean) * [1, 0, 0] + shape.mean * [0, 1, 1]  # both halves on the left side
    height, crotch = points[:, 2].max(), points[shape.tape.crotch, 2]
    shoulder, elbow, wrist = joints["upperarm01.L"], joints["lowerarm01.L"], joints["wrist.L"]
    hand = wrist + 0.7 * (wrist - elbow)
    body = [joints["neck01"], joints["root"], joints["upperleg01.L"], joints["lowerleg01.L"]]
    is_arm = distance_to_chain(points, shoulder, elbow, wrist, hand) < distance_to_chain(points, *body)
    sleeve = (points - shoulder) @ (elbow - shoulder) / np.sum((elbow - shoulder) ** 2) < 0.6
    belt = crotch + 0.095 * height
    shirt = (points[:, 2] > belt) & (points[:, 2] < joints["neck01"][2] - 0.012 * height) & (~is_arm | sleeve)
    shorts = (points[:, 2] <= belt) & (points[:, 2] > crotch - 0.12 * height) & ~is_arm
    return np.where(shirt, 1, np.where(shorts, 2, 0)).astype(np.uint8)


def pack(array, dtype) -> str:
    return base64.b64encode(np.asarray(array).astype(dtype).tobytes()).decode()


def for_browser(points) -> np.ndarray:
    """glTF and three.js have y pointing up instead of z."""
    return np.stack([points[..., 0], points[..., 2], -points[..., 1]], axis=-1)


def export(shape: ShapeModel, weights, covariance, parts) -> dict:
    # 16-bit integers are a quarter of the size. The mean is stored in steps of 0.1 mm.
    scales = np.abs(shape.directions).max(axis=(1, 2)) / 32767
    tape = shape.tape
    return {
        "mean": pack(np.round(for_browser(shape.mean) * 1e4), "<i2"),
        "directions": pack(np.round(for_browser(shape.directions) / scales[:, None, None]), "<i2"),
        "scales": scales.tolist(), "average": shape.average.tolist(), "parts": pack(parts, "u1"),
        "rings": {name: {"a": ring.a.tolist(), "b": ring.b.tolist(), "t": ring.t.round(4).tolist()} for name, ring in tape.rings.items()},
        "crotch": tape.crotch, "shoulders": list(tape.shoulders),
        "weights": weights.tolist(), "covariance": covariance.tolist(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=Path("data/twin/model.json"))
    parser.add_argument("--bodym", type=Path, default=Path("data/bodym"), help="Folder for the downloaded tables")
    args = parser.parse_args()
    columns = list(MEASURES.values())
    train = load_people(args.bodym, "train")
    # Two groups of other people that the model never sees while learning.
    tests = {part: load_people(args.bodym, part) for part in ("testA", "testB")}

    model = {"measures": list(MEASURES), "bodies": {}}
    errors = {part: [] for part in tests}
    for sex, gender in SEXES.items():
        people = train[train.gender == sex]
        weights, covariance = statistics.fit(people.height_cm, people.weight_kg, people[columns].to_numpy())
        for part, table in tests.items():
            for _, person in table[table.gender == sex].iterrows():
                mean, _ = statistics.predict(weights, covariance, person.height_cm, person.weight_kg, {})
                errors[part].append(np.abs(mean - person[columns].to_numpy(dtype=float)))
        bodies, faces, joints = random_bodies(gender)
        shape = learn_shape(bodies, place_tape(bodies.mean(axis=0), faces, joints))
        bmi = people.weight_kg / (people.height_cm / 100) ** 2
        model["bodies"][sex] = export(shape, weights, covariance, clothes(shape, joints)) | {
            # Outside of what 98 % of the measured people had, the estimate is only a guess and the page says so.
            "range": {"height": people.height_cm.quantile([0.01, 0.99]).round().tolist(), "bmi": bmi.quantile([0.01, 0.99]).round(1).tolist()},
        }
        model["faces"] = pack(faces, "<u2")  # fewer than 65,536 points
    print(pd.DataFrame({part: np.mean(rows, axis=0) for part, rows in errors.items()}, index=list(MEASURES))
          .rename_axis("Mean error in cm").round(2))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(model, separators=(",", ":")))
    print(f"{args.output}: {args.output.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
