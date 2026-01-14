from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response

from app.models.schemas import (
    ActiveSpaceCheckRequest,
    ActiveSpaceOut,
    ComparePreset,
    ConformerCreate,
    ConformerOut,
    DatasetListOut,
    DatasetOut,
    GeometryOut,
    MeshRequest,
    MoleculeCreate,
    MoleculeOut,
    ProjectCreate,
    ProjectOut,
    ReportCreateResponse,
    ReportSpec,
    SampleLoadResponse,
    SampleOut,
    SuggestActiveSpaceResponse,
    WizardDefaultsOut,
    WizardRunRequest,
    WizardRunResponse,
)
from app.parsers.cube import cube_stats, parse_cube
from app.parsers.xyz import parse_xyz
from app.services.datasets import derive_label, detect_dataset_type
from app.services.geometry import infer_bonds
from app.services.mesh.generate import MeshResult, generate_mesh_glb, save_glb
from app.services.reports.generate import generate_html_report
from app.services.samples import SampleDefinition, resolve_sample_root, sample_definitions
from app.services.sanity_checks.checks import run_sanity_checks
from app.services.wizard.adapter import WizardContext, defaults as wizard_defaults, run_wizard
from app.storage.db import _deserialize, _serialize, _utc_now, connect, fetch_all, fetch_one
from app.storage.paths import (
    cache_mesh_dir,
    conformer_dir,
    dataset_dir,
    geometry_dir,
    reports_dir,
    sanitize_filename,
    volumetrics_dir,
)

router = APIRouter(prefix="/api")


def _row_to_project(row: Any) -> ProjectOut:
    return ProjectOut(id=row["id"], name=row["name"], created_at=datetime.fromisoformat(row["created_at"]))


def _row_to_molecule(row: Any) -> MoleculeOut:
    return MoleculeOut(
        id=row["id"],
        project_id=row["project_id"],
        name=row["name"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _row_to_conformer(row: Any) -> ConformerOut:
    return ConformerOut(
        id=row["id"],
        molecule_id=row["molecule_id"],
        label=row["label"],
        geometry_source=row["geometry_source"],
        atoms=_deserialize(row["atoms_json"]),
        bonds=_deserialize(row["bonds_json"]),
        metadata=_deserialize(row["metadata_json"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _row_to_dataset(row: Any) -> DatasetOut:
    return DatasetOut(
        id=row["id"],
        conformer_id=row["conformer_id"],
        type=row["type"],
        label=row["label"],
        source_format=row["source_format"],
        cube_filename=row["cube_filename"],
        grid=_deserialize(row["grid_json"]),
        stats=_deserialize(row["stats_json"]),
        orbital=_deserialize(row["orbital_json"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _get_conformer_parent_ids(conn: Any, conformer_id: str) -> tuple[str, str]:
    row = fetch_one(
        conn,
        """
        SELECT conformers.id, molecules.id AS molecule_id, molecules.project_id AS project_id
        FROM conformers
        JOIN molecules ON molecules.id = conformers.molecule_id
        WHERE conformers.id = ?
        """,
        (conformer_id,),
    )
    if not row:
        raise HTTPException(status_code=404, detail="Conformer not found")
    return row["project_id"], row["molecule_id"]


def _get_sample_definition(sample_id: str) -> SampleDefinition:
    for sample in sample_definitions():
        if sample.id == sample_id:
            return sample
    raise HTTPException(status_code=404, detail="Sample not found")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/samples", response_model=list[SampleOut])
def list_samples() -> list[SampleOut]:
    entries: list[SampleOut] = []
    for sample in sample_definitions():
        sample_root = resolve_sample_root(sample)
        cube_count = len(list(sample_root.glob(sample.cube_glob))) if sample_root.exists() else 0
        entries.append(
            SampleOut(
                id=sample.id,
                label=sample.label,
                description=sample.description,
                dataset_count=cube_count,
            )
        )
    return entries


@router.post("/samples/{sample_id}/load", response_model=SampleLoadResponse)
def load_sample(sample_id: str) -> SampleLoadResponse:
    sample = _get_sample_definition(sample_id)
    sample_root = resolve_sample_root(sample)
    if not sample_root.exists():
        raise HTTPException(status_code=404, detail="Sample data folder not found")
    xyz_path = sample_root / sample.xyz_filename
    if not xyz_path.exists():
        raise HTTPException(status_code=404, detail="Sample XYZ file not found")
    cube_paths = sorted(sample_root.glob(sample.cube_glob))
    if not cube_paths:
        raise HTTPException(status_code=404, detail="Sample cube files not found")

    content = xyz_path.read_text(encoding="utf-8", errors="ignore")
    result = parse_xyz(content)
    bonds = infer_bonds(result.atoms)
    project_id = str(uuid.uuid4())
    molecule_id = str(uuid.uuid4())
    conformer_id = str(uuid.uuid4())
    created_at = _utc_now()
    project_name = f"Sample - {sample.label}"

    with connect(router.db_config) as conn:
        conn.execute(
            "INSERT INTO projects (id, name, created_at) VALUES (?, ?, ?)",
            (project_id, project_name, created_at),
        )
        conn.execute(
            "INSERT INTO molecules (id, project_id, name, created_at) VALUES (?, ?, ?, ?)",
            (molecule_id, project_id, sample.molecule_name, created_at),
        )
        conn.execute(
            """
            INSERT INTO conformers (id, molecule_id, label, geometry_source, atoms_json, bonds_json, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                conformer_id,
                molecule_id,
                sample.conformer_label,
                "xyz",
                _serialize(result.atoms),
                _serialize(bonds),
                _serialize({}),
                created_at,
            ),
        )

        for idx, cube_path in enumerate(cube_paths):
            dataset_id = str(uuid.uuid4())
            safe_name = sanitize_filename(cube_path.name)
            dataset_path = dataset_dir(project_id, molecule_id, conformer_id, dataset_id)
            dataset_path.mkdir(parents=True, exist_ok=True)
            output_cube = dataset_path / "data.cube"
            output_cube.write_bytes(cube_path.read_bytes())

            cube = parse_cube(output_cube)
            stats = cube_stats(cube.values)
            dataset_type = detect_dataset_type(safe_name)
            label = derive_label(safe_name, dataset_type, idx + 1)
            grid = {"origin": cube.origin, "axis_vectors": cube.axis_vectors, "dims": cube.dims}
            conn.execute(
                """
                INSERT INTO datasets (id, conformer_id, type, label, source_format, cube_filename, grid_json, stats_json, orbital_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dataset_id,
                    conformer_id,
                    dataset_type,
                    label,
                    "cube",
                    "data.cube",
                    _serialize(grid),
                    _serialize(stats),
                    _serialize({}),
                    _utc_now(),
                ),
            )
        conn.commit()

    geom_dir = geometry_dir(project_id, molecule_id, conformer_id)
    geom_dir.mkdir(parents=True, exist_ok=True)
    geom_path = geom_dir / "geometry.xyz"
    geom_path.write_text(content, encoding="utf-8")

    return SampleLoadResponse(
        sample_id=sample.id,
        project_id=project_id,
        project_name=project_name,
        molecule_id=molecule_id,
        conformer_id=conformer_id,
        dataset_count=len(cube_paths),
    )


@router.post("/projects", response_model=ProjectOut)
def create_project(payload: ProjectCreate) -> ProjectOut:
    project_id = str(uuid.uuid4())
    created_at = _utc_now()
    with connect(router.db_config) as conn:
        conn.execute(
            "INSERT INTO projects (id, name, created_at) VALUES (?, ?, ?)",
            (project_id, payload.name, created_at),
        )
        conn.commit()
    return ProjectOut(id=project_id, name=payload.name, created_at=datetime.fromisoformat(created_at))


@router.get("/projects", response_model=list[ProjectOut])
def list_projects() -> list[ProjectOut]:
    with connect(router.db_config) as conn:
        rows = fetch_all(conn, "SELECT * FROM projects ORDER BY created_at DESC")
    return [_row_to_project(row) for row in rows]


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: str) -> ProjectOut:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT * FROM projects WHERE id = ?", (project_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")
    return _row_to_project(row)


@router.delete("/projects/{project_id}")
def delete_project(project_id: str) -> dict[str, str]:
    with connect(router.db_config) as conn:
        if not fetch_one(conn, "SELECT id FROM projects WHERE id = ?", (project_id,)):
            raise HTTPException(status_code=404, detail="Project not found")
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
    return {"status": "deleted"}


@router.post("/projects/{project_id}/molecules", response_model=MoleculeOut)
def create_molecule(project_id: str, payload: MoleculeCreate) -> MoleculeOut:
    molecule_id = str(uuid.uuid4())
    created_at = _utc_now()
    with connect(router.db_config) as conn:
        if not fetch_one(conn, "SELECT id FROM projects WHERE id = ?", (project_id,)):
            raise HTTPException(status_code=404, detail="Project not found")
        conn.execute(
            "INSERT INTO molecules (id, project_id, name, created_at) VALUES (?, ?, ?, ?)",
            (molecule_id, project_id, payload.name, created_at),
        )
        conn.commit()
    return MoleculeOut(
        id=molecule_id,
        project_id=project_id,
        name=payload.name,
        created_at=datetime.fromisoformat(created_at),
    )


@router.get("/projects/{project_id}/molecules", response_model=list[MoleculeOut])
def list_molecules(project_id: str) -> list[MoleculeOut]:
    with connect(router.db_config) as conn:
        rows = fetch_all(conn, "SELECT * FROM molecules WHERE project_id = ? ORDER BY created_at", (project_id,))
    return [_row_to_molecule(row) for row in rows]


@router.get("/molecules/{molecule_id}", response_model=MoleculeOut)
def get_molecule(molecule_id: str) -> MoleculeOut:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT * FROM molecules WHERE id = ?", (molecule_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Molecule not found")
    return _row_to_molecule(row)


@router.post("/molecules/{molecule_id}/conformers", response_model=ConformerOut)
def create_conformer(molecule_id: str, payload: ConformerCreate) -> ConformerOut:
    conformer_id = str(uuid.uuid4())
    created_at = _utc_now()
    with connect(router.db_config) as conn:
        if not fetch_one(conn, "SELECT id FROM molecules WHERE id = ?", (molecule_id,)):
            raise HTTPException(status_code=404, detail="Molecule not found")
        conn.execute(
            """
            INSERT INTO conformers (id, molecule_id, label, geometry_source, atoms_json, bonds_json, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                conformer_id,
                molecule_id,
                payload.label,
                "xyz",
                _serialize([]),
                _serialize([]),
                _serialize({}),
                created_at,
            ),
        )
        conn.commit()
    return ConformerOut(
        id=conformer_id,
        molecule_id=molecule_id,
        label=payload.label,
        geometry_source="xyz",
        atoms=[],
        bonds=[],
        metadata={},
        created_at=datetime.fromisoformat(created_at),
    )


@router.get("/molecules/{molecule_id}/conformers", response_model=list[ConformerOut])
def list_conformers(molecule_id: str) -> list[ConformerOut]:
    with connect(router.db_config) as conn:
        rows = fetch_all(conn, "SELECT * FROM conformers WHERE molecule_id = ? ORDER BY created_at", (molecule_id,))
    return [_row_to_conformer(row) for row in rows]


@router.get("/conformers/{conformer_id}", response_model=ConformerOut)
def get_conformer(conformer_id: str) -> ConformerOut:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT * FROM conformers WHERE id = ?", (conformer_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Conformer not found")
    return _row_to_conformer(row)


@router.post("/conformers/{conformer_id}/upload/xyz")
def upload_xyz(conformer_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".xyz"):
        raise HTTPException(status_code=400, detail="Only .xyz files are supported")
    content = file.file.read().decode("utf-8", errors="ignore")
    result = parse_xyz(content)
    bonds = infer_bonds(result.atoms)

    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT * FROM conformers WHERE id = ?", (conformer_id,))
        if not row:
            raise HTTPException(status_code=404, detail="Conformer not found")
        conn.execute(
            "UPDATE conformers SET atoms_json = ?, bonds_json = ?, geometry_source = ? WHERE id = ?",
            (_serialize(result.atoms), _serialize(bonds), "xyz", conformer_id),
        )
        conn.commit()
        project_id, molecule_id = _get_conformer_parent_ids(conn, conformer_id)
    geom_dir = geometry_dir(project_id, molecule_id, conformer_id)
    geom_dir.mkdir(parents=True, exist_ok=True)
    geom_path = geom_dir / "geometry.xyz"
    geom_path.write_text(content, encoding="utf-8")

    elements = sorted({atom["element"] for atom in result.atoms})
    return {"atom_count": len(result.atoms), "elements": elements}


@router.post("/conformers/{conformer_id}/upload/cubes", response_model=DatasetListOut)
def upload_cubes(conformer_id: str, files: list[UploadFile] = File(...)) -> DatasetListOut:
    datasets: list[DatasetOut] = []
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT * FROM conformers WHERE id = ?", (conformer_id,))
        if not row:
            raise HTTPException(status_code=404, detail="Conformer not found")
        project_id, molecule_id = _get_conformer_parent_ids(conn, conformer_id)
        for idx, upload in enumerate(files):
            if not upload.filename or not upload.filename.lower().endswith(".cube"):
                continue
            dataset_id = str(uuid.uuid4())
            safe_name = sanitize_filename(upload.filename)
            dataset_path = dataset_dir(project_id, molecule_id, conformer_id, dataset_id)
            dataset_path.mkdir(parents=True, exist_ok=True)
            cube_path = dataset_path / "data.cube"
            cube_path.write_bytes(upload.file.read())

            cube = parse_cube(cube_path)
            stats = cube_stats(cube.values)
            dataset_type = detect_dataset_type(safe_name)
            label = derive_label(safe_name, dataset_type, idx + 1)
            grid = {"origin": cube.origin, "axis_vectors": cube.axis_vectors, "dims": cube.dims}
            created_at = _utc_now()
            conn.execute(
                """
                INSERT INTO datasets (id, conformer_id, type, label, source_format, cube_filename, grid_json, stats_json, orbital_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dataset_id,
                    conformer_id,
                    dataset_type,
                    label,
                    "cube",
                    "data.cube",
                    _serialize(grid),
                    _serialize(stats),
                    _serialize({}),
                    created_at,
                ),
            )
            datasets.append(
                DatasetOut(
                    id=dataset_id,
                    conformer_id=conformer_id,
                    type=dataset_type,
                    label=label,
                    source_format="cube",
                    cube_filename="data.cube",
                    grid=grid,
                    stats=stats,
                    orbital={},
                    created_at=datetime.fromisoformat(created_at),
                )
            )
        conn.commit()
    return DatasetListOut(datasets=datasets)


@router.get("/conformers/{conformer_id}/geometry", response_model=GeometryOut)
def get_geometry(conformer_id: str) -> GeometryOut:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT * FROM conformers WHERE id = ?", (conformer_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Conformer not found")
    atoms = _deserialize(row["atoms_json"]) or []
    bonds = _deserialize(row["bonds_json"]) or []
    metadata = _deserialize(row["metadata_json"]) or {}
    return GeometryOut(atoms=atoms, bonds=bonds, metadata=metadata)


@router.get("/conformers/{conformer_id}/datasets", response_model=DatasetListOut)
def list_datasets(conformer_id: str, type: str | None = None, search: str | None = None) -> DatasetListOut:
    query = "SELECT * FROM datasets WHERE conformer_id = ?"
    params: list[Any] = [conformer_id]
    if type:
        query += " AND type = ?"
        params.append(type)
    if search:
        query += " AND label LIKE ?"
        params.append(f"%{search}%")
    query += " ORDER BY created_at"
    with connect(router.db_config) as conn:
        rows = fetch_all(conn, query, params)
    return DatasetListOut(datasets=[_row_to_dataset(row) for row in rows])


@router.get("/datasets/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: str) -> DatasetOut:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT * FROM datasets WHERE id = ?", (dataset_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return _row_to_dataset(row)


@router.post("/datasets/{dataset_id}/mesh")
def mesh(dataset_id: str, payload: MeshRequest, request: Request) -> Response:
    with connect(router.db_config) as conn:
        dataset_row = fetch_one(conn, "SELECT * FROM datasets WHERE id = ?", (dataset_id,))
        if not dataset_row:
            raise HTTPException(status_code=404, detail="Dataset not found")
        conformer_id = dataset_row["conformer_id"]
        project_id, molecule_id = _get_conformer_parent_ids(conn, conformer_id)
        cache_row = fetch_one(
            conn,
            """
            SELECT * FROM mesh_cache WHERE dataset_id = ? AND iso_value = ? AND sign_mode = ?
            """,
            (dataset_id, payload.iso_value, payload.sign_mode),
        )
        if cache_row:
            mesh_path = Path(cache_row["mesh_path"])
            if mesh_path.exists():
                etag = cache_row["etag"]
                if request.headers.get("if-none-match") == etag:
                    return Response(status_code=304, headers={"ETag": etag})
                return FileResponse(mesh_path, media_type="model/gltf-binary", headers={"ETag": etag})

        dataset_path = dataset_dir(project_id, molecule_id, conformer_id, dataset_id) / "data.cube"
        cube = parse_cube(dataset_path)
        mesh_result: MeshResult = generate_mesh_glb(
            cube.values,
            cube.origin,
            cube.axis_vectors,
            payload.iso_value,
            payload.sign_mode,
        )
        mesh_dir = cache_mesh_dir(project_id, molecule_id, conformer_id, dataset_id)
        mesh_dir.mkdir(parents=True, exist_ok=True)
        mesh_file = mesh_dir / f"{mesh_result.etag}.glb"
        save_glb(mesh_file, mesh_result.glb_bytes)
        cache_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO mesh_cache (id, dataset_id, iso_value, sign_mode, mesh_path, etag, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (cache_id, dataset_id, payload.iso_value, payload.sign_mode, str(mesh_file), mesh_result.etag, _utc_now()),
        )
        conn.commit()
        return FileResponse(mesh_file, media_type="model/gltf-binary", headers={"ETag": mesh_result.etag})


@router.get("/conformers/{conformer_id}/active-space", response_model=ActiveSpaceOut)
def get_active_space(conformer_id: str) -> ActiveSpaceOut:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT selected_json FROM active_space WHERE conformer_id = ?", (conformer_id,))
    if not row:
        return ActiveSpaceOut(selected_dataset_ids=[])
    return ActiveSpaceOut(selected_dataset_ids=_deserialize(row["selected_json"]) or [])


@router.put("/conformers/{conformer_id}/active-space", response_model=ActiveSpaceOut)
def put_active_space(conformer_id: str, payload: ActiveSpaceOut) -> ActiveSpaceOut:
    with connect(router.db_config) as conn:
        if not fetch_one(conn, "SELECT id FROM conformers WHERE id = ?", (conformer_id,)):
            raise HTTPException(status_code=404, detail="Conformer not found")
        conn.execute(
            "INSERT INTO active_space (conformer_id, selected_json, updated_at) VALUES (?, ?, ?)"
            " ON CONFLICT(conformer_id) DO UPDATE SET selected_json = excluded.selected_json, updated_at = excluded.updated_at",
            (conformer_id, _serialize(payload.selected_dataset_ids), _utc_now()),
        )
        conn.commit()
    return payload


@router.post("/conformers/{conformer_id}/active-space/check", response_model=dict)
def check_active_space(conformer_id: str, payload: ActiveSpaceCheckRequest) -> dict:
    with connect(router.db_config) as conn:
        conformer_row = fetch_one(conn, "SELECT * FROM conformers WHERE id = ?", (conformer_id,))
        if not conformer_row:
            raise HTTPException(status_code=404, detail="Conformer not found")
        dataset_rows = fetch_all(conn, "SELECT * FROM datasets WHERE conformer_id = ?", (conformer_id,))
    atoms = _deserialize(conformer_row["atoms_json"]) or []
    metadata = _deserialize(conformer_row["metadata_json"]) or {}
    datasets = []
    for row in dataset_rows:
        datasets.append(
            {
                "id": row["id"],
                "type": row["type"],
                "label": row["label"],
                "orbital": _deserialize(row["orbital_json"]) or {},
            }
        )
    return run_sanity_checks(atoms, metadata, datasets, payload.selected_dataset_ids)


@router.get("/conformers/{conformer_id}/compare-preset", response_model=ComparePreset)
def get_compare_preset(conformer_id: str) -> ComparePreset:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT preset_json FROM compare_preset WHERE conformer_id = ?", (conformer_id,))
    if not row:
        return ComparePreset(mode="side_by_side")
    return ComparePreset(**_deserialize(row["preset_json"]))


@router.put("/conformers/{conformer_id}/compare-preset", response_model=ComparePreset)
def put_compare_preset(conformer_id: str, payload: ComparePreset) -> ComparePreset:
    with connect(router.db_config) as conn:
        if not fetch_one(conn, "SELECT id FROM conformers WHERE id = ?", (conformer_id,)):
            raise HTTPException(status_code=404, detail="Conformer not found")
        conn.execute(
            "INSERT INTO compare_preset (conformer_id, preset_json, updated_at) VALUES (?, ?, ?)"
            " ON CONFLICT(conformer_id) DO UPDATE SET preset_json = excluded.preset_json, updated_at = excluded.updated_at",
            (conformer_id, _serialize(payload.model_dump()), _utc_now()),
        )
        conn.commit()
    return payload


@router.get("/conformers/{conformer_id}/wizard/defaults", response_model=WizardDefaultsOut)
def get_wizard_defaults(conformer_id: str) -> WizardDefaultsOut:
    with connect(router.db_config) as conn:
        conformer_row = fetch_one(conn, "SELECT * FROM conformers WHERE id = ?", (conformer_id,))
        if not conformer_row:
            raise HTTPException(status_code=404, detail="Conformer not found")
        dataset_rows = fetch_all(conn, "SELECT * FROM datasets WHERE conformer_id = ? AND type = 'orbital'", (conformer_id,))
    metadata = _deserialize(conformer_row["metadata_json"]) or {}
    orbitals = [
        {
            "id": row["id"],
            "label": row["label"],
            "orbital": _deserialize(row["orbital_json"]) or {},
        }
        for row in dataset_rows
    ]
    result = wizard_defaults(WizardContext(orbitals=orbitals), metadata.get("total_electrons"), metadata.get("multiplicity"))
    return WizardDefaultsOut(**result)


@router.post("/conformers/{conformer_id}/wizard/run", response_model=WizardRunResponse)
def run_wizard_endpoint(conformer_id: str, payload: WizardRunRequest) -> WizardRunResponse:
    with connect(router.db_config) as conn:
        conformer_row = fetch_one(conn, "SELECT * FROM conformers WHERE id = ?", (conformer_id,))
        if not conformer_row:
            raise HTTPException(status_code=404, detail="Conformer not found")
        dataset_rows = fetch_all(conn, "SELECT * FROM datasets WHERE conformer_id = ? AND type = 'orbital'", (conformer_id,))
    orbitals = [
        {
            "id": row["id"],
            "label": row["label"],
            "orbital": _deserialize(row["orbital_json"]) or {},
        }
        for row in dataset_rows
    ]
    result = run_wizard(WizardContext(orbitals=orbitals), payload.model_dump())
    return WizardRunResponse(groups=result["groups"], proposed_active_space_dataset_ids=result["proposed_active_space_dataset_ids"])


@router.post("/conformers/{conformer_id}/wizard/apply", response_model=ActiveSpaceOut)
def apply_wizard(conformer_id: str, payload: ActiveSpaceOut) -> ActiveSpaceOut:
    return put_active_space(conformer_id, payload)


@router.post("/conformers/{conformer_id}/reports", response_model=ReportCreateResponse)
def create_report(conformer_id: str, payload: ReportSpec) -> ReportCreateResponse:
    report_id = str(uuid.uuid4())
    with connect(router.db_config) as conn:
        if not fetch_one(conn, "SELECT id FROM conformers WHERE id = ?", (conformer_id,)):
            raise HTTPException(status_code=404, detail="Conformer not found")
        project_id, molecule_id = _get_conformer_parent_ids(conn, conformer_id)
        output_dir = reports_dir(project_id, molecule_id, conformer_id, report_id)
        report_result = generate_html_report(payload.model_dump(), output_dir)
        conn.execute(
            "INSERT INTO reports (id, conformer_id, format, file_path, report_spec_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (report_id, conformer_id, "html", str(report_result.report_path), _serialize(payload.model_dump()), _utc_now()),
        )
        conn.commit()
    return ReportCreateResponse(report_id=report_id, format="html", download_url=f"/api/reports/{report_id}/download")


@router.get("/reports/{report_id}/download")
def download_report(report_id: str) -> Response:
    with connect(router.db_config) as conn:
        row = fetch_one(conn, "SELECT file_path FROM reports WHERE id = ?", (report_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    path = Path(row["file_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report file missing")
    return FileResponse(path, media_type="text/html")


@router.post("/conformers/{conformer_id}/suggest-active-space", response_model=SuggestActiveSpaceResponse)
def suggest_active_space(_: str) -> SuggestActiveSpaceResponse:
    return SuggestActiveSpaceResponse(suggestions=[])


@router.post("/molecules/{molecule_id}/conformers/import/orca")
def import_orca(_: str) -> dict[str, str]:
    raise HTTPException(status_code=501, detail="ORCA import requires external tooling and is not configured.")


@router.post("/molecules/{molecule_id}/conformers/import/pyscf")
def import_pyscf(_: str) -> dict[str, str]:
    raise HTTPException(status_code=501, detail="PySCF import requires external tooling and is not configured.")
