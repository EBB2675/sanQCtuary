from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.storage.paths import sample_data_root


@dataclass(frozen=True)
class SampleDefinition:
    id: str
    label: str
    description: str
    molecule_name: str
    conformer_label: str
    folder: str
    xyz_filename: str
    cube_glob: str


def sample_definitions() -> list[SampleDefinition]:
    return [
        SampleDefinition(
            id="vt_high",
            label="VT - High",
            description="VT high-spin orbitals with multiple MO cubes.",
            molecule_name="VT",
            conformer_label="High",
            folder="VT",
            xyz_filename="High.xyz",
            cube_glob="High*.cube",
        ),
        SampleDefinition(
            id="mno2plus_cas_gs_extended",
            label="MnO2+ - CAS GS Extended",
            description="MnO2+ CAS ground state orbitals (extended).",
            molecule_name="MnO2+",
            conformer_label="CAS GS Extended",
            folder="mno2plus",
            xyz_filename="CAS_GS_EXTENDED.xyz",
            cube_glob="CAS_GS_EXTENDED*.cube",
        ),
    ]


def resolve_sample_root(sample: SampleDefinition) -> Path:
    return sample_data_root() / sample.folder
