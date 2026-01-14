from __future__ import annotations

import os
from pathlib import Path


def data_root() -> Path:
    env = os.getenv("SANQ_DATA_DIR")
    if env:
        return Path(env)
    repo_root = Path(__file__).resolve().parents[4]
    return repo_root / "data"


def sample_data_root() -> Path:
    repo_root = Path(__file__).resolve().parents[4]
    return repo_root / "sample_data"


def project_dir(project_id: str) -> Path:
    return data_root() / "projects" / project_id


def molecule_dir(project_id: str, molecule_id: str) -> Path:
    return project_dir(project_id) / "molecules" / molecule_id


def conformer_dir(project_id: str, molecule_id: str, conformer_id: str) -> Path:
    return molecule_dir(project_id, molecule_id) / "conformers" / conformer_id


def geometry_dir(project_id: str, molecule_id: str, conformer_id: str) -> Path:
    return conformer_dir(project_id, molecule_id, conformer_id) / "geometry"


def volumetrics_dir(project_id: str, molecule_id: str, conformer_id: str) -> Path:
    return conformer_dir(project_id, molecule_id, conformer_id) / "volumetrics"


def dataset_dir(project_id: str, molecule_id: str, conformer_id: str, dataset_id: str) -> Path:
    return volumetrics_dir(project_id, molecule_id, conformer_id) / dataset_id


def cache_mesh_dir(project_id: str, molecule_id: str, conformer_id: str, dataset_id: str) -> Path:
    return conformer_dir(project_id, molecule_id, conformer_id) / "cache" / "meshes" / dataset_id


def reports_dir(project_id: str, molecule_id: str, conformer_id: str, report_id: str) -> Path:
    return conformer_dir(project_id, molecule_id, conformer_id) / "reports" / report_id


def sanitize_filename(name: str) -> str:
    safe = "".join(c for c in name if c.isalnum() or c in ("_", "-", "."))
    return safe or "file"
