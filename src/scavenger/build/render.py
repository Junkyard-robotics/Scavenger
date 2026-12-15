"""Views, all drawn from our own solids (S11): glTF, SVG line plate and PNG thumbnail."""

from __future__ import annotations

import itertools
import re
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from build123d import Compound, export_step

#: Colour roles of the site, as used in files that cannot read CSS.
PALETTE = {
    "reused": (39, 165, 103),
    "body": (166, 173, 184),
    "soft": (74, 80, 90),
    "adapter": (242, 153, 28),
    "context": (205, 200, 188),
}
VIEW = np.array([-0.55, -0.75, 0.48])


@dataclass
class Mesh:
    vertices: np.ndarray  # millimetres, z up
    faces: np.ndarray


def to_mesh(shape, tolerance: float, angle: float = 0.16) -> Mesh:
    vertices, faces = shape.tessellate(tolerance, angle)
    points = np.array([[v.X, v.Y, v.Z] for v in vertices], dtype=float)
    return Mesh(np.round(points, 4), np.array(faces, dtype=np.int64))


def moved(mesh: Mesh, pose: np.ndarray) -> Mesh:
    return Mesh(mesh.vertices @ pose[:3, :3].T + pose[:3, 3], mesh.faces)


def write_step(solids, path: Path) -> None:
    """STEP with a fixed date and fixed counters: the kernel numbers usages per process."""
    export_step(Compound(children=list(solids)), str(path), timestamp="2026-12-15T00:00:00")
    counter = itertools.count(1)
    pattern = r"(NEXT_ASSEMBLY_USAGE_OCCURRENCE\()'\d+'"
    text = path.read_text(encoding="utf-8")
    text = re.sub(pattern, lambda m: f"{m.group(1)}'{next(counter)}'", text)
    path.write_text(text, encoding="utf-8")


def gltf_points(points: np.ndarray) -> np.ndarray:
    """glTF is y up and in metres."""
    return np.column_stack([points[:, 0], points[:, 2], -points[:, 1]]) / 1000.0


def gltf_vector(v) -> list[float]:
    return [round(float(c), 6) + 0.0 for c in gltf_points(np.array([v], dtype=float))[0]]


def glb(meshes: dict[str, Mesh], colours: dict[str, str]) -> bytes:
    """One node per component, named after it."""
    scene = trimesh.Scene()
    for name, mesh in meshes.items():
        part = trimesh.Trimesh(gltf_points(mesh.vertices), mesh.faces, process=False)
        # glTF colour factors are linear, the palette is sRGB.
        srgb = np.array(PALETTE[colours.get(name, "body")]) / 255
        linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
        rgb = [round(float(c) * 255) for c in linear]
        part.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(
                name=colours.get(name, "body"),
                baseColorFactor=[*rgb, 255],
                metallicFactor=0.05,
                roughnessFactor=0.75,
                doubleSided=True,
            )
        )
        scene.add_geometry(part, node_name=name, geom_name=name)
    return scene.export(file_type="glb")


def _camera(view: np.ndarray) -> np.ndarray:
    """Rows: right, up, towards the viewer."""
    back = view / np.linalg.norm(view)
    right = np.cross([0.0, 0.0, 1.0], back)
    right /= np.linalg.norm(right)
    return np.array([right, np.cross(back, right), back])


def thumbnail(meshes: dict[str, Mesh], colours: dict[str, str], size: int = 480) -> bytes:
    """Flat-shaded picture on a transparent ground, by a small z-buffer rasteriser."""
    grid = size * 2
    camera = _camera(VIEW)
    flat = {n: m.vertices @ camera.T for n, m in meshes.items()}
    everything = np.vstack(list(flat.values()))
    low, high = everything.min(0), everything.max(0)
    scale = 0.88 * grid / max(high[0] - low[0], high[1] - low[1])
    centre = (low + high) / 2
    depth = np.full((grid, grid), -np.inf)
    colour = np.zeros((grid, grid, 3))
    label = np.zeros((grid, grid), dtype=np.int32)
    skin = 0.006 * float(high[2] - low[2])
    light = np.array([0.25, 0.55, 0.8])
    light = light / np.linalg.norm(light)
    for index, (name, mesh) in enumerate(meshes.items(), start=1):
        base = np.array(PALETTE[colours.get(name, "body")], float)
        points = flat[name]
        screen = np.column_stack(
            [
                (points[:, 0] - centre[0]) * scale + grid / 2,
                grid / 2 - (points[:, 1] - centre[1]) * scale,
                points[:, 2],
            ]
        )
        for tri, world in zip(screen[mesh.faces], points[mesh.faces], strict=True):
            normal = np.cross(world[1] - world[0], world[2] - world[0])
            norm = np.linalg.norm(normal)
            if norm == 0:
                continue
            shade = 0.5 + 0.5 * abs(float(normal @ light)) / norm
            _fill(tri, base * shade, index, depth, colour, label, skin)
    edge = np.zeros_like(label, dtype=bool)
    edge[1:, :] |= label[1:, :] != label[:-1, :]
    edge[:, 1:] |= label[:, 1:] != label[:, :-1]
    colour[edge] = (34, 38, 43)
    alpha = ((label > 0) | edge).astype(float) * 255
    rgba = np.dstack([colour * (alpha[..., None] / 255), alpha])
    small = rgba.reshape(size, 2, size, 2, 4).mean(axis=(1, 3))
    cover = np.maximum(small[..., 3:] / 255, 1e-6)
    small[..., :3] = small[..., :3] / cover
    return png(np.clip(np.round(small), 0, 255).astype(np.uint8))


def _fill(tri, rgb, index, depth, colour, label, skin: float = 0.0) -> None:
    """``skin``: how far in front of another part a point must lie to cover it."""
    grid = depth.shape[0]
    x0, y0 = np.maximum(np.floor(tri[:, :2].min(0)).astype(int), 0)
    x1, y1 = np.minimum(np.ceil(tri[:, :2].max(0)).astype(int), grid - 1)
    if x1 < x0 or y1 < y0:
        return
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
    if abs(area) < 1e-9:
        return
    ys, xs = np.mgrid[y0 : y1 + 1, x0 : x1 + 1] + 0.5
    u = ((bx - xs) * (cy - ys) - (cx - xs) * (by - ys)) / area
    v = ((cx - xs) * (ay - ys) - (ax - xs) * (cy - ys)) / area
    w = 1 - u - v
    z = u * az + v * bz + w * cz
    window = (slice(y0, y1 + 1), slice(x0, x1 + 1))
    hit = (
        (u >= -1e-6)
        & (v >= -1e-6)
        & (w >= -1e-6)
        & (z > depth[window] + skin * ((label[window] != index) & (label[window] > 0)))
    )
    depth[window][hit] = z[hit]
    colour[window][hit] = rgb
    label[window][hit] = index


def png(pixels: np.ndarray) -> bytes:
    height, width, _ = pixels.shape
    raw = b"".join(b"\x00" + row.tobytes() for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        )

    head = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", head)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def svg_plate(meshes: dict[str, Mesh], colours: dict[str, str], caption: str) -> str:
    """Line drawing: silhouette and crease edges of each part, hidden lines left out."""
    camera = _camera(VIEW)
    flat = {n: m.vertices @ camera.T for n, m in meshes.items()}
    everything = np.vstack(list(flat.values()))
    low, high = everything.min(0), everything.max(0)
    scale = 360 / max(high[0] - low[0], high[1] - low[1])
    centre = (low + high) / 2

    def project(points: np.ndarray) -> np.ndarray:
        out = np.empty_like(points)
        out[:, 0] = (points[:, 0] - centre[0]) * scale + 200
        out[:, 1] = 200 - (points[:, 1] - centre[1]) * scale
        out[:, 2] = points[:, 2]
        return out

    screens = {n: project(p) for n, p in flat.items()}
    depth = np.full((800, 800), -np.inf)
    dummy, label = np.zeros((800, 800, 3)), np.zeros((800, 800), dtype=np.int32)
    for name, mesh in meshes.items():
        for tri in screens[name][mesh.faces]:
            _fill(tri * np.array([2, 2, 1]), 0, 1, depth, dummy, label)
    bias = 0.012 * float(np.ptp(everything[:, 2]) or 1)
    body = []
    for name, mesh in meshes.items():
        lines = _visible_edges(flat[name], screens[name], mesh.faces, depth, bias)
        if lines:
            path = "".join(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" for a, b in lines)
            body.append(
                f'<path class="{colours.get(name, "body")}" data-part="{name}" d="{path}"/>'
            )
    style = (
        "path{fill:none;stroke:#22262b;stroke-width:1.1;stroke-linecap:round}"
        "path.reused{stroke:#1f8a55}@media(prefers-color-scheme:dark){path{stroke:#e7e9ec}"
        "path.reused{stroke:#4bd08e}}"
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img">'
        f"<title>{caption}</title><style>{style}</style>{''.join(body)}</svg>\n"
    )


def _visible_edges(points, screen, faces, depth, bias):
    """Silhouettes and creases, cut into pieces and kept where nothing is in front."""
    _, merged = np.unique(np.round(points, 3), axis=0, return_inverse=True)
    merged = merged.reshape(-1)
    corner = points[faces]
    normals = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    size = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = normals / np.where(size == 0, 1, size)
    shared: dict[tuple[int, int], list[tuple[int, int, int]]] = {}
    for f, (a, b, c) in enumerate(faces):
        for i, j in ((a, b), (b, c), (c, a)):
            key = tuple(sorted((int(merged[i]), int(merged[j]))))
            if key[0] != key[1]:
                shared.setdefault(key, []).append((f, int(i), int(j)))
    out = []
    for key in sorted(shared):
        uses = shared[key]
        if len(uses) == 2:
            n1, n2 = normals[uses[0][0]], normals[uses[1][0]]
            silhouette = (n1[2] > 0) != (n2[2] > 0)
            if not silhouette and float(n1 @ n2) > 0.82:
                continue
        a, b = screen[uses[0][1]], screen[uses[0][2]]
        pieces = max(1, int(np.hypot(*(b - a)[:2]) / 4))
        steps = [a + (b - a) * t / pieces for t in range(pieces + 1)]
        run = None
        for s, e in itertools.pairwise(steps):
            mid = (s + e) / 2
            px, py = int(mid[0] * 2), int(mid[1] * 2)
            near = depth[max(0, py - 1) : py + 2, max(0, px - 1) : px + 2]
            seen = near.size and mid[2] + bias >= float(np.median(near))
            if seen:
                run = (run[0], e) if run else (s, e)
            elif run:
                out.append(run)
                run = None
        if run:
            out.append(run)
    return out
