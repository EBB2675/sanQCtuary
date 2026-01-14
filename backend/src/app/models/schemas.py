from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str


class ProjectOut(BaseModel):
    id: str
    name: str
    created_at: datetime


class MoleculeCreate(BaseModel):
    name: str


class MoleculeOut(BaseModel):
    id: str
    project_id: str
    name: str
    created_at: datetime


class ConformerCreate(BaseModel):
    label: str


class Atom(BaseModel):
    element: str
    x: float
    y: float
    z: float


class Bond(BaseModel):
    i: int
    j: int


class ConformerMetadata(BaseModel):
    charge: int | None = None
    multiplicity: int | None = None
    total_electrons: int | None = None
    method: str | None = None
    basis: str | None = None
    program_version: str | None = None
    file_hashes: dict[str, str] | None = None
    provenance: dict[str, str] | None = None


class ConformerOut(BaseModel):
    id: str
    molecule_id: str
    label: str
    geometry_source: str
    atoms: list[Atom] | None = None
    bonds: list[Bond] | None = None
    metadata: ConformerMetadata | None = None
    created_at: datetime


class GeometryOut(BaseModel):
    atoms: list[Atom]
    bonds: list[Bond]
    metadata: ConformerMetadata | None = None


DatasetType = Literal[
    "orbital",
    "electron_density",
    "spin_density",
    "difference_density",
    "nto",
]


class GridMetadata(BaseModel):
    origin: list[float]
    axis_vectors: list[list[float]]
    dims: list[int]


class DatasetStats(BaseModel):
    min: float
    max: float
    mean: float
    std: float
    max_abs: float


class OrbitalMetadata(BaseModel):
    mo_index: int | None = None
    energy_hartree: float | None = None
    occupation: float | None = None
    symmetry_label: str | None = None


class DatasetOut(BaseModel):
    id: str
    conformer_id: str
    type: DatasetType
    label: str
    source_format: str
    cube_filename: str | None = None
    grid: GridMetadata | None = None
    stats: DatasetStats | None = None
    orbital: OrbitalMetadata | None = None
    created_at: datetime


class DatasetListOut(BaseModel):
    datasets: list[DatasetOut]


class MeshRequest(BaseModel):
    iso_value: float = Field(gt=0)
    sign_mode: Literal["pos", "neg", "both"]


class ActiveSpaceOut(BaseModel):
    selected_dataset_ids: list[str]


class ActiveSpaceCheckRequest(BaseModel):
    selected_dataset_ids: list[str]


class ActiveSpaceCheckResult(BaseModel):
    cas: dict[str, int | None]
    warnings: list[dict[str, str]]
    info: list[dict[str, str]]
    derived: dict[str, int | None]


class ComparePreset(BaseModel):
    mode: Literal["side_by_side", "overlay"]
    left_dataset_id: str | None = None
    right_dataset_id: str | None = None
    left_settings: dict[str, float | str] | None = None
    right_settings: dict[str, float | str] | None = None


class WizardDefaultsOut(BaseModel):
    nel: int | None = None
    norb: int | None = None
    mult: int = 1


class WizardRunRequest(BaseModel):
    nel: int
    norb: int
    mult: int
    hole_constraints: list[dict[str, object]] = []
    particle_constraints: list[dict[str, object]] = []
    full_ci_groups: list[dict[str, object]] = []


class WizardRunResponse(BaseModel):
    groups: list[dict[str, object]]
    proposed_active_space_dataset_ids: list[str]


class ReportSpec(BaseModel):
    conformer_id: str
    selected_dataset_ids: list[str]
    viewer_settings: dict[str, object]
    active_space: dict[str, object]
    provenance: dict[str, object]
    figures: dict[str, str]


class ReportCreateResponse(BaseModel):
    report_id: str
    format: Literal["html", "pdf"]
    download_url: str


class SuggestActiveSpaceRequest(BaseModel):
    selected_dataset_ids: list[str] = []


class SuggestActiveSpaceResponse(BaseModel):
    suggestions: list[dict[str, object]]


class SampleOut(BaseModel):
    id: str
    label: str
    description: str | None = None
    dataset_count: int


class SampleLoadResponse(BaseModel):
    sample_id: str
    project_id: str
    project_name: str
    molecule_id: str
    conformer_id: str
    dataset_count: int
