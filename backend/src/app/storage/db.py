from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class DatabaseConfig:
    db_path: Path


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _serialize(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), sort_keys=True)


def _deserialize(raw: str | None) -> Any:
    if raw is None:
        return None
    return json.loads(raw)


def init_db(config: DatabaseConfig) -> None:
    config.db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(config.db_path) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS molecules (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS conformers (
                id TEXT PRIMARY KEY,
                molecule_id TEXT NOT NULL,
                label TEXT NOT NULL,
                geometry_source TEXT NOT NULL,
                atoms_json TEXT,
                bonds_json TEXT,
                metadata_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(molecule_id) REFERENCES molecules(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS datasets (
                id TEXT PRIMARY KEY,
                conformer_id TEXT NOT NULL,
                type TEXT NOT NULL,
                label TEXT NOT NULL,
                source_format TEXT NOT NULL,
                cube_filename TEXT,
                grid_json TEXT,
                stats_json TEXT,
                orbital_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conformer_id) REFERENCES conformers(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS mesh_cache (
                id TEXT PRIMARY KEY,
                dataset_id TEXT NOT NULL,
                iso_value REAL NOT NULL,
                sign_mode TEXT NOT NULL,
                mesh_path TEXT NOT NULL,
                etag TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS active_space (
                conformer_id TEXT PRIMARY KEY,
                selected_json TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(conformer_id) REFERENCES conformers(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS compare_preset (
                conformer_id TEXT PRIMARY KEY,
                preset_json TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(conformer_id) REFERENCES conformers(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS wizard_runs (
                id TEXT PRIMARY KEY,
                conformer_id TEXT NOT NULL,
                input_json TEXT NOT NULL,
                output_json TEXT NOT NULL,
                proposed_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conformer_id) REFERENCES conformers(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS reports (
                id TEXT PRIMARY KEY,
                conformer_id TEXT NOT NULL,
                format TEXT NOT NULL,
                file_path TEXT NOT NULL,
                report_spec_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(conformer_id) REFERENCES conformers(id) ON DELETE CASCADE
            );
            """
        )


def connect(config: DatabaseConfig) -> sqlite3.Connection:
    conn = sqlite3.connect(config.db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def fetch_one(conn: sqlite3.Connection, query: str, params: Iterable[Any] = ()) -> sqlite3.Row | None:
    cur = conn.execute(query, params)
    return cur.fetchone()


def fetch_all(conn: sqlite3.Connection, query: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
    cur = conn.execute(query, params)
    return cur.fetchall()


__all__ = [
    "DatabaseConfig",
    "_utc_now",
    "_serialize",
    "_deserialize",
    "init_db",
    "connect",
    "fetch_one",
    "fetch_all",
]
