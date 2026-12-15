"""Rigid transforms between port frames. Matrices are 4 x 4, millimetres, column vectors."""

from __future__ import annotations

import numpy as np


def frame_matrix(origin, z, x) -> np.ndarray:
    z, x = np.asarray(z, float), np.asarray(x, float)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, origin
    return m


#: Two mated ports face each other: origins meet, x axes agree, z axes oppose.
FLIP = np.diag([1.0, -1.0, -1.0, 1.0])


def mate(fixed: np.ndarray, moving: np.ndarray) -> np.ndarray:
    """Transform that brings the part carrying ``moving`` onto the port ``fixed``."""
    return fixed @ FLIP @ np.linalg.inv(moving)


def as_list(m: np.ndarray) -> list[list[float]]:
    return [[round(float(v), 6) + 0.0 for v in row] for row in m]
