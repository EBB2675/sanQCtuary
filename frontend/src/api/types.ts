export interface Project {
  id: string;
  name: string;
  created_at: string;
}

export interface Molecule {
  id: string;
  project_id: string;
  name: string;
  created_at: string;
}

export interface Conformer {
  id: string;
  molecule_id: string;
  label: string;
  geometry_source: string;
  atoms: Atom[];
  bonds: Bond[];
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface Atom {
  element: string;
  x: number;
  y: number;
  z: number;
}

export interface Bond {
  i: number;
  j: number;
}

export interface Dataset {
  id: string;
  conformer_id: string;
  type: string;
  label: string;
  source_format: string;
  grid?: {
    origin: number[];
    axis_vectors: number[][];
    dims: number[];
  } | null;
  stats?: {
    min: number;
    max: number;
    mean: number;
    std: number;
    max_abs: number;
  };
  orbital?: {
    mo_index?: number;
    energy_hartree?: number;
    occupation?: number;
  };
}

export interface ActiveSpace {
  selected_dataset_ids: string[];
}

export interface ActiveSpaceCheckResult {
  cas: { n_electrons: number | null; n_orbitals: number | null };
  warnings: { code: string; message: string }[];
  info: { code: string; message: string }[];
  derived: { total_electrons?: number; charge?: number; multiplicity?: number };
}

export interface SampleEntry {
  id: string;
  label: string;
  description?: string;
  dataset_count: number;
}

export interface SampleLoadResponse {
  sample_id: string;
  project_id: string;
  project_name: string;
  molecule_id: string;
  conformer_id: string;
  dataset_count: number;
}
