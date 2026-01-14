from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from skimage import measure


@dataclass(frozen=True)
class MeshResult:
    glb_bytes: bytes
    etag: str


def _vertex_to_world(vertices: np.ndarray, origin: list[float], axis_vectors: list[list[float]]) -> np.ndarray:
    axis = np.array(axis_vectors, dtype=np.float32)
    origin_arr = np.array(origin, dtype=np.float32)
    return origin_arr + vertices @ axis


def _mesh_from_values(
    values: np.ndarray,
    origin: list[float],
    axis_vectors: list[list[float]],
    iso_value: float,
    color: tuple[int, int, int, int],
) -> trimesh.Trimesh:
    verts, faces, normals, _ = measure.marching_cubes(values, level=iso_value)
    verts = _vertex_to_world(verts, origin, axis_vectors)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, vertex_normals=normals, process=False)
    mesh.visual.vertex_colors = np.tile(np.array(color, dtype=np.uint8), (verts.shape[0], 1))
    return mesh


def generate_mesh_glb(
    values: np.ndarray,
    origin: list[float],
    axis_vectors: list[list[float]],
    iso_value: float,
    sign_mode: str,
) -> MeshResult:
    if sign_mode not in {"pos", "neg", "both"}:
        raise ValueError("Invalid sign mode.")
    min_val = float(np.min(values))
    max_val = float(np.max(values))
    scene = trimesh.Scene()
    if sign_mode in {"pos", "both"}:
        if min_val <= iso_value <= max_val:
            mesh_pos = _mesh_from_values(values, origin, axis_vectors, iso_value, (35, 102, 255, 220))
            scene.add_geometry(mesh_pos, node_name="positive")
    if sign_mode in {"neg", "both"}:
        neg_level = -iso_value
        if min_val <= neg_level <= max_val:
            mesh_neg = _mesh_from_values(values, origin, axis_vectors, neg_level, (230, 68, 68, 220))
            scene.add_geometry(mesh_neg, node_name="negative")
    glb = scene.export(file_type="glb")
    if isinstance(glb, bytes):
        glb_bytes = glb
    else:
        glb_bytes = glb.encode("utf-8")
    etag = hashlib.sha256(glb_bytes).hexdigest()
    return MeshResult(glb_bytes=glb_bytes, etag=etag)


def save_glb(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
