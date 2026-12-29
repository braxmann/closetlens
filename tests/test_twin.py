import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from scripts.app.build_twin import export
from wardrobe.twin import statistics
from wardrobe.twin.shape import UP, Ring, Tape, cut, learn_shape

CORNERS, LEVELS = 40, 21
BODY_JS = Path("wardrobe/web/static/twin/body.js")


def cylinder(radius, height, center=(0.0, 0.0)):
    """A tube standing on the floor: (vertices, faces). radius may be one value per level."""
    angle = np.arange(CORNERS) * 2 * np.pi / CORNERS
    circle = np.stack([np.cos(angle), np.sin(angle)], axis=1)
    radius = np.broadcast_to(radius, LEVELS)
    vertices = np.concatenate([
        np.column_stack([circle * r + center, np.full(CORNERS, z)]) for r, z in zip(radius, np.linspace(0, height, LEVELS))
    ])
    faces = []
    for level in range(LEVELS - 1):
        for corner in range(CORNERS):
            a, b = level * CORNERS + corner, level * CORNERS + (corner + 1) % CORNERS
            faces += [[a, b, a + CORNERS], [b, b + CORNERS, a + CORNERS]]
    return vertices, np.array(faces)


def girth(radius):
    """Circumference in cm of the polygon that stands for a circle."""
    return CORNERS * 2 * np.sin(np.pi / CORNERS) * radius * 100


def test_tape_goes_around_the_nearest_part_only():
    trunk, faces = cylinder(0.15, 1.0)
    arm, arm_faces = cylinder(0.05, 1.0, center=(0.4, 0.0))
    vertices, faces = np.concatenate([trunk, arm]), np.concatenate([faces, arm_faces + len(trunk)])
    # The ring also crosses the diagonals of the faces, which lie slightly inside the circle.
    assert cut(vertices, faces, UP * 0.52, UP).length(vertices) == pytest.approx(girth(0.15), rel=0.01)
    assert cut(vertices, faces, np.array([0.4, 0, 0.52]), UP).length(vertices) == pytest.approx(girth(0.05), rel=0.01)


def test_tape_spans_dents():
    angle = np.arange(8) * np.pi / 4
    star = np.column_stack([np.cos(angle), np.sin(angle)]) * np.where(np.arange(8) % 2, 0.3, 1.0)[:, None]
    vertices = np.concatenate([np.column_stack([star, np.full(8, z)]) for z in (0.0, 1.0)])
    faces = np.array([f for i in range(8) for f in ([i, (i + 1) % 8, i + 8], [(i + 1) % 8, (i + 1) % 8 + 8, i + 8])])
    assert cut(vertices, faces, UP * 0.5, UP).length(vertices) == pytest.approx(4 * np.sqrt(2) * 100)


def test_plane_beside_the_body_is_an_error():
    vertices, faces = cylinder(0.1, 1.0)
    with pytest.raises(ValueError):
        cut(vertices, faces, UP * 5, UP)


@pytest.fixture(scope="module")
def tube_model():
    """A "body" that is a tube with its own girth at chest and waist."""
    rng = np.random.default_rng(0)
    heights, chests, waists = rng.uniform(1.5, 2.0, 300), rng.uniform(0.13, 0.2, 300), rng.uniform(0.1, 0.2, 300)
    levels = np.linspace(0, 1, LEVELS)
    bodies = np.stack([
        cylinder(np.interp(levels, [0.4, 0.7], [waist, chest]), height)[0]
        for height, chest, waist in zip(heights, chests, waists)
    ])

    def ring(level):
        start = level * CORNERS + np.arange(CORNERS)
        return Ring(start, start + CORNERS, np.full(CORNERS, 0.5))

    crotch, shoulder = 9 * CORNERS, 16 * CORNERS
    return learn_shape(bodies, Tape({"chest": ring(15), "waist": ring(5)}, crotch, (shoulder, shoulder + CORNERS // 2)))


def test_body_gets_the_wanted_measurements(tube_model):
    wanted = tube_model.average + [6.0, 5.0, -8.0, 6.0 * 0.45, 5.0 / np.pi]
    measured = tube_model.tape.measure(tube_model.body(wanted))
    assert list(measured) == ["height", "chest", "waist", "inseam", "shoulders"]
    np.testing.assert_allclose(list(measured.values()), wanted, atol=0.05)


@pytest.fixture(scope="module")
def people():
    """1,000 invented people whose waist follows their weight and whose chest follows their waist."""
    rng = np.random.default_rng(1)
    height, weight = rng.normal(172, 8, 1000), rng.normal(75, 12, 1000)
    waist = 40 + 0.6 * weight + rng.normal(0, 4, 1000)
    chest = 30 + 0.8 * waist + rng.normal(0, 1, 1000)
    inseam, shoulders = 0.45 * height + rng.normal(0, 1, 1000), 0.22 * height + rng.normal(0, 1, 1000)
    return height, weight, np.column_stack([chest, waist, inseam, shoulders])


def test_known_waist_makes_the_chest_more_certain(people):
    weights, covariance = statistics.fit(*people)
    mean, error = statistics.predict(weights, covariance, 172, 75, {})
    assert mean[1] == pytest.approx(85, abs=0.7)
    assert error[1] == pytest.approx(4, rel=0.1)
    better, smaller = statistics.predict(weights, covariance, 172, 75, {1: 95.0})
    assert better[1] == 95 and smaller[1] == 0
    assert better[0] == pytest.approx(30 + 0.8 * 95, abs=0.7)
    assert smaller[0] == pytest.approx(1, rel=0.1) and smaller[0] < error[0] / 2


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_browser_calculates_the_same_as_python(tube_model, people, tmp_path):
    weights, covariance = statistics.fit(*people)
    raw = {"measures": ["chest", "waist", "inseam", "shoulders"], "faces": "", "bodies": {
        "female": export(tube_model, weights, covariance, np.zeros(len(tube_model.mean))),
    }}
    (tmp_path / "model.json").write_text(json.dumps(raw))
    shutil.copy(BODY_JS, tmp_path / "body.mjs")  # .mjs tells every Node version that it is a module
    (tmp_path / "run.mjs").write_text("""
        import { readFileSync } from "node:fs";
        import { decodeModel, estimate, measureBody, shapeBody } from "./body.mjs";
        const model = decodeModel(JSON.parse(readFileSync(new URL("model.json", import.meta.url))));
        const measures = estimate(model, { sex: "female", height: 168, weight: 64, known: { waist: 80, inseam: 77 } });
        const body = model.bodies.female;
        const wanted = body.average.map((value, i) => value + [4, 3, -5, 1.8, 0.95][i]);
        console.log(JSON.stringify({ measures: Object.values(measures), wanted, got: measureBody(body, shapeBody(body, wanted)) }));
    """)
    result = subprocess.run(["node", str(tmp_path / "run.mjs")], capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == 0, result.stderr
    browser = json.loads(result.stdout)
    mean, error = statistics.predict(weights, covariance, 168, 64, {1: 80.0, 2: 77.0})
    np.testing.assert_allclose([m["value"] for m in browser["measures"]], mean, atol=1e-6)
    np.testing.assert_allclose([m["error"] for m in browser["measures"]], error, atol=1e-6)
    np.testing.assert_allclose(browser["got"], browser["wanted"], atol=0.1)  # numbers are rounded in the file
