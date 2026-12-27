"""Estimate body measurements from height and weight, learned from people who were measured in a 3D scanner."""
import numpy as np


def features(height, weight) -> np.ndarray:
    """A curved surface over height (cm) and weight (kg). Centred and scaled, so all terms have a similar size."""
    h = (np.asarray(height, dtype=float) - 170) / 10
    w = (np.asarray(weight, dtype=float) - 75) / 15
    return np.stack([np.ones_like(h), h, w, h * h, h * w, w * w], axis=-1)


def fit(height, weight, measures) -> tuple[np.ndarray, np.ndarray]:
    """Least squares. Returns (weights, covariance); the covariance says how people of the same height and weight differ."""
    x = features(height, weight)
    weights, *_ = np.linalg.lstsq(x, measures, rcond=None)
    residuals = measures - x @ weights
    return weights, residuals.T @ residuals / (len(x) - x.shape[1])


def predict(weights, covariance, height, weight, known: dict[int, float]) -> tuple[np.ndarray, np.ndarray]:
    """Estimated measurements of one person and their standard deviations. known: column -> measured value.

    Each known value shifts the others the way they vary together in real people, and makes them more certain
    (conditioning a Gaussian distribution, one value at a time). body.js does the same for the page.
    """
    mean = features(height, weight) @ weights
    covariance = covariance.copy()
    for column, value in known.items():
        gain = covariance[:, column] / covariance[column, column]
        mean = mean + gain * (value - mean[column])
        covariance = covariance - np.outer(gain, covariance[column])
        covariance[column, :] = covariance[:, column] = 0  # exactly zero, so the same value cannot divide by noise
    return mean, np.sqrt(np.clip(np.diag(covariance), 0, None))
