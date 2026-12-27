"""Measure body meshes and learn how a body changes with each measurement.

All meshes share the same triangles. Only the positions of the points differ, so point 4711 is the navel of every body.
Units: metres, z points up, the feet stand on z = 0.
"""
from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull

UP = np.array([0.0, 0.0, 1.0])


@dataclass
class Ring:
    """A tape around the body. Point i lies on the edge between vertices a[i] and b[i], at the share t[i].

    Tied to the mesh and not to a height in cm, it sits at the same spot on every body.
    """
    a: np.ndarray
    b: np.ndarray
    t: np.ndarray

    def length(self, vertices) -> np.ndarray:
        """Length in cm. vertices is (..., points, 3), so many bodies can be measured at once."""
        t = self.t[:, None]
        points = vertices[..., self.a, :] * (1 - t) + vertices[..., self.b, :] * t
        return np.linalg.norm(points - np.roll(points, 1, axis=-2), axis=-1).sum(axis=-1) * 100


def cut(vertices, faces, point, normal) -> Ring:
    """Cut the body with a plane and put a tape around the piece nearest to point: the trunk, not the arms beside it."""
    normal = normal / np.linalg.norm(normal)
    distance = (vertices - point) @ normal
    corners = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges, index = np.unique(np.sort(corners, axis=1), axis=0, return_inverse=True)
    crossed = distance[edges[:, 0]] * distance[edges[:, 1]] < 0
    if not crossed.any():
        raise ValueError("The plane does not touch the body")

    # Two crossed edges of the same triangle are neighbours. Following neighbours gives one closed line per body part.
    number = np.full(len(edges), -1)
    number[crossed] = np.arange(crossed.sum())
    in_face = number[index.reshape(3, -1)]
    in_face = np.sort(in_face[:, (in_face >= 0).sum(axis=0) == 2], axis=0)[1:]
    links = coo_matrix((np.ones(in_face.shape[1]), in_face), shape=(crossed.sum(),) * 2)
    _, part = connected_components(links, directed=False)

    edges = edges[crossed]
    start, end = distance[edges[:, 0]], distance[edges[:, 1]]
    t = start / (start - end)
    points = vertices[edges[:, 0]] * (1 - t)[:, None] + vertices[edges[:, 1]] * t[:, None]
    # Two directions inside the plane, to describe the cut in 2D.
    side = np.cross(normal, [0, 1, 0] if abs(normal[1]) < 0.9 else [1, 0, 0])
    side = side / np.linalg.norm(side)
    plane = np.stack([side, np.cross(normal, side)], axis=1)
    flat, target = points @ plane, point @ plane
    candidates = [p for p in np.unique(part) if (part == p).sum() > 8]  # tiny pieces are eyes or teeth
    nearest = min(candidates, key=lambda p: np.linalg.norm(flat[part == p].mean(axis=0) - target))
    chosen = np.flatnonzero(part == nearest)
    # A tape does not follow dents, it spans them: the convex hull.
    chosen = chosen[ConvexHull(flat[chosen]).vertices]
    return Ring(edges[chosen, 0], edges[chosen, 1], t[chosen])


@dataclass
class Tape:
    """All measurements of a body: rings for the girths and single points for the lengths."""
    rings: dict[str, Ring]
    crotch: int
    shoulders: tuple[int, int]

    def measure(self, vertices) -> dict[str, np.ndarray]:
        floor = vertices[..., 2].min(axis=-1)
        left, right = self.shoulders
        return {
            "height": (vertices[..., 2].max(axis=-1) - floor) * 100,
            **{name: ring.length(vertices) for name, ring in self.rings.items()},
            "inseam": (vertices[..., self.crotch, 2] - floor) * 100,
            "shoulders": np.linalg.norm(vertices[..., left, :] - vertices[..., right, :], axis=-1) * 100,
        }


def place_tape(vertices, faces, joints: dict[str, np.ndarray]) -> Tape:
    """Find the places to measure on the average body. Heights below are shares of the body height."""
    height = vertices[:, 2].max()
    middle = np.abs(vertices[:, 0]) < 0.004

    def around_trunk(z):
        return cut(vertices, faces, UP * z * height, UP)

    def around_leg(z):
        chain = [joints["foot.L"], joints["lowerleg01.L"], joints["upperleg01.L"]]
        x = np.interp(z * height, [joint[2] for joint in chain], [joint[0] for joint in chain])
        return cut(vertices, faces, np.array([x, 0, z * height]), UP)

    def extreme(around, heights, best):
        return best((around(z) for z in heights), key=lambda ring: ring.length(vertices))

    between_legs = np.flatnonzero(middle & (vertices[:, 2] > 0.3 * height) & (vertices[:, 2] < 0.6 * height))
    crotch = int(between_legs[vertices[between_legs, 2].argmin()])
    crotch_height = vertices[crotch, 2] / height
    # Going up, the girth of the trunk jumps where the arms join it.
    armpit = next(z for z in np.arange(0.68, 0.82, 0.005)
                  if around_trunk(z + 0.005).length(vertices) - around_trunk(z).length(vertices) > 8)
    shoulder, elbow = joints["upperarm01.L"], joints["lowerarm01.L"]
    rings = {
        "chest": extreme(around_trunk, np.arange(armpit - 0.05, armpit + 0.001, 0.005), max),
        "waist": extreme(around_trunk, np.arange(0.58, 0.67, 0.005), min),
        "hip": extreme(around_trunk, np.arange(crotch_height + 0.005, crotch_height + 0.09, 0.005), max),
        "thigh": around_leg(crotch_height - 0.075),
        "calf": extreme(around_leg, np.arange(0.17, 0.26, 0.005), max),
        "bicep": cut(vertices, faces, shoulder + 0.6 * (elbow - shoulder), elbow - shoulder),
    }
    top = [joints[f"upperarm01.{side}"] + np.array([0, 0, 0.03]) for side in "LR"]
    shoulders = tuple(int(np.linalg.norm(vertices - point, axis=1).argmin()) for point in top)
    return Tape(rings, crotch, shoulders)


@dataclass
class ShapeModel:
    """A body as "average plus so many cm of each measurement": mean + sum((wanted - average) * direction)."""
    mean: np.ndarray        # (points, 3)
    directions: np.ndarray  # (measurements, points, 3), metres per cm
    average: np.ndarray     # (measurements,), cm
    tape: Tape

    def body(self, wanted, rounds: int = 6) -> np.ndarray:
        """The body with the wanted measurements in cm, in the order of Tape.measure()."""
        asked = np.array(wanted, dtype=float)
        for _ in range(rounds):
            vertices = self.mean + np.tensordot(asked - self.average, self.directions, axes=1)
            # Girths are not exactly linear, so ask for a little more or less until the tape shows the wanted value.
            asked += wanted - np.array(list(self.tape.measure(vertices).values()))
        return vertices


def learn_shape(bodies, tape: Tape) -> ShapeModel:
    """Learn from many random bodies (bodies, points, 3) where each point moves when one measurement grows by 1 cm."""
    mean = bodies.mean(axis=0)
    measures = np.stack(list(tape.measure(bodies).values()), axis=1)
    average, spread = measures.mean(axis=0), measures.std(axis=0)
    x = np.column_stack([np.ones(len(bodies)), (measures - average) / spread])
    # Ridge regression: the small penalty keeps similar measurements such as hip and thigh from working against each other.
    penalty = np.diag([0.0] + [0.01 * len(bodies)] * len(average))
    solution = np.linalg.solve(x.T @ x + penalty, x.T @ bodies.reshape(len(bodies), -1))
    directions = solution[1:] / spread[:, None]
    return ShapeModel(solution[0].reshape(mean.shape), directions.reshape(len(average), *mean.shape), average, tape)
