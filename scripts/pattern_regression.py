"""M16 baseline: estimate GarmentCode shirt and sleeve lengths from a front silhouette."""
import argparse
import io
import json
from pathlib import Path

import joblib
import numpy as np
from PIL import Image, ImageDraw, ImageOps

SIZE = 40


def features(mask):
    box = mask.getbbox()
    if box is None:
        raise ValueError("Empty silhouette")
    image = ImageOps.pad(mask.crop(box), (SIZE, SIZE), color=0)
    return np.asarray(image, dtype=np.float32).reshape(-1) / 255


def mesh_mask(data):
    import trimesh
    mesh = trimesh.load(io.BytesIO(data), file_type="ply", process=False)
    points = mesh.vertices[:, :2].copy()
    points[:, 1] *= -1
    points -= points.min(axis=0)
    points *= (SIZE * 2 - 2) / points.max()
    points = points.round().astype(int)
    mask = Image.new("L", (SIZE * 2, SIZE * 2))
    draw = ImageDraw.Draw(mask)
    for triangle in points[mesh.faces]:
        draw.polygon(triangle.flatten().tolist(), fill=255)
    return mask


def train(args):
    import pyarrow.parquet as pq
    import yaml
    from sklearn.ensemble import ExtraTreesRegressor

    split = {path: name for name, paths in json.loads(args.splits.read_text()).items() for path in paths}
    samples = {"training": [], "test": []}
    labels = {}
    # Files for each design share an element id. Collect only eligible design labels on the first pass.
    table = pq.ParquetFile(args.parquet)
    for batch in table.iter_batches(batch_size=16):
        for row in batch.to_pylist():
            if row["kind"] != "design_params":
                continue
            design = yaml.load(row["data"], Loader=yaml.CSafeLoader)["design"]
            meta = design["meta"]
            if meta["upper"]["v"] != "Shirt" or meta["bottom"]["v"] or design["sleeve"]["sleeveless"]["v"]:
                continue
            # The left half then has its own sleeve, but the label would only describe the right one.
            if design["left"]["enable_asym"]["v"]:
                continue
            key = (row["batch"], row["body"], row["element"])
            group = split.get(f"garments_5000_{key[0]}/{key[1]}_body/{key[2]}")
            if group in samples:
                labels[key] = (group, [design["shirt"]["length"]["v"], design["sleeve"]["length"]["v"]])
    for batch in table.iter_batches(batch_size=16):
        for row in batch.to_pylist():
            key = (row["batch"], row["body"], row["element"])
            if row["kind"] == "sim_mesh" and key in labels:
                group, target = labels[key]
                samples[group].append((features(mesh_mask(row["data"])), target))
    if any(len(part) < 2 for part in samples.values()):
        raise ValueError("Too few matching shirts in the official training or test split")
    x, y = zip(*samples["training"])
    test_x, test_y = zip(*samples["test"])
    model = ExtraTreesRegressor(n_estimators=100, random_state=0, n_jobs=1).fit(x, y)
    predicted = model.predict(test_x)
    print(json.dumps({"train": len(x), "test": len(test_x), "fields": ["shirt.length", "sleeve.length"],
                      "mae": np.abs(predicted - test_y).mean(axis=0).tolist(),
                      "median_baseline_mae": np.abs(np.median(y, axis=0) - test_y).mean(axis=0).tolist()}))
    joblib.dump(model, args.model)


def predict(args):
    with Image.open(args.cutout) as image:
        if "A" not in image.getbands():
            raise ValueError("Use the transparent garment cutout from the wardrobe")
        feature = features(image.getchannel("A").point(lambda x: 255 if x > 127 else 0))
    length, sleeve = joblib.load(args.model).predict([feature])[0]
    print(json.dumps({"shirt": {"length": float(length)}, "sleeve": {"length": float(sleeve)}}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    training = sub.add_parser("train")
    training.add_argument("parquet", type=Path)
    training.add_argument("splits", type=Path)
    training.add_argument("model", type=Path)
    inference = sub.add_parser("predict")
    inference.add_argument("model", type=Path)
    inference.add_argument("cutout", type=Path)
    args = parser.parse_args()
    (train if args.action == "train" else predict)(args)


if __name__ == "__main__":
    main()
