"""Access to the Fashion Product Images dataset built by scripts/dataset/prepare_dataset.py."""
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from PIL import Image

from wardrobe.evaluation.split import add_labels

DATASET_DIR = Path("data/datasets/fashion_products")
PRODUCTS_PATH = DATASET_DIR / "products.parquet"
SPLIT_PATH = DATASET_DIR / "split.parquet"
TEST_SET_PATH = DATASET_DIR / "test_set.parquet"
VALIDATION_SET_PATH = DATASET_DIR / "validation_set.parquet"
SET_PATHS = {"test": TEST_SET_PATH, "validation": VALIDATION_SET_PATH}


def load_products() -> pd.DataFrame:
    """One row per product with its labels, without images: those would make the table ~400 MB."""
    label_columns = [name for name in pq.read_schema(PRODUCTS_PATH).names if name != "image"]
    return pd.read_parquet(PRODUCTS_PATH, columns=label_columns)


def load_training_products() -> pd.DataFrame:
    """The products of the training split with our labels, NaN where the dataset has none."""
    products = add_labels(load_products()).merge(pd.read_parquet(SPLIT_PATH), on="id")
    return products[products["split"] == "train"]


def load_images(ids: list[int]) -> dict[int, Image.Image]:
    """Images for the given product ids, read in one pass."""
    table = pd.read_parquet(PRODUCTS_PATH, columns=["id", "image"], filters=[("id", "in", list(ids))])
    return {int(row.id): Image.open(BytesIO(row.image)) for row in table.itertuples()}


def load_image_bytes(ids: np.ndarray) -> list[bytes]:
    """The compressed images in the order of ids. For training, where the DataLoader workers decode them later."""
    table = pq.read_table(PRODUCTS_PATH, columns=["id", "image"], filters=[("id", "in", ids.tolist())]).to_pandas()
    by_id = dict(zip(table["id"].astype(int), table["image"]))
    return [by_id[int(id)] for id in ids]
