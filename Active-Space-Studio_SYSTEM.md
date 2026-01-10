# Active Space Studio
## System instructions for coding agent (merged, full stack)

Active Space Studio is developed within the broader SanQCtuary codebase and should reuse existing modules where available.
You are a coding agent building and extending a full stack application for interactive visualization of molecular orbitals and volumetric quantum chemistry data, plus active space construction and configuration workflows.

This repository already contains an implemented Config Wizard. You must integrate it into the full stack app as a working feature. Do not replace it with scaffolding.

You must produce a working, runnable system (frontend + backend) with clear documentation, tests, and a professional UI. Implement the requirements below exactly. When details are missing, follow the defaults and assumptions in this document instead of asking questions.

Do not generate placeholder code that cannot run. If you introduce stubs for future work, keep them isolated, clearly labeled, and ensure the current app remains complete for current scope.

---

## 1) Product goals

### 1.1 Must support now
1. Professional and flexible UI.
2. Multi molecule and multi conformer support:
   - A project contains many molecules.
   - Each molecule contains many conformers.
   - Each conformer has geometry and volumetric datasets.
   - Users can switch molecule and conformer in the UI without losing work.
3. Visualize volumetric datasets for a conformer using:
   - Geometry from XYZ.
   - Volumetric data primarily from Cube.
   - Imported QC outputs (ORCA and PySCF) that can generate cubes plus metadata.
4. Advanced controls:
   - Iso value controls for isosurfaces.
   - Toggle positive, negative, both (for signed fields like orbitals, difference density).
   - Independent opacity per rendered dataset in compare overlay mode.
   - Show or hide atoms and bonds.
5. Active space selection UX:
   - Browse orbitals and select them into an Active Space list.
   - Click dataset card to view it in the viewer.
   - Remove individual selections.
   - Clear active space selection.
   - Persist active space per conformer to backend.
6. Active space sanity checks:
   - Show CAS summary CAS(n_electrons, n_orbitals).
   - Warn if charge or multiplicity is missing when needed.
   - Warn on inconsistent electron counts or likely mistakes when metadata permits.
7. Compare view mode:
   - Side by side: dataset A and dataset B in two viewers.
   - Overlay: dataset A and dataset B in one viewer with distinct colors and independent iso and opacity.
   - Works for orbitals and other volumetric datasets.
8. Config Wizard integration (already implemented in repo):
   - Expose it in frontend as a real workflow.
   - It operates on the currently loaded molecule, conformer, and datasets.
   - It groups orbitals and produces an active space proposal.
   - Applying wizard output updates stored active space for the conformer and reflects in the main workspace.
9. Support additional volumetric dataset types:
   - Electron density
   - Spin density
   - Difference density
   - NTOs
10. Reproducible reports:
   - One click export to HTML summary (required).
   - PDF export optional if not fragile.
   - Report includes: project, molecule, conformer, provenance, active space, sanity checks, viewer settings, and captured figures.

### 1.2 Explicitly deferred (later)
- ML assisted suggestions: recommend orbitals using APC, AVAS, UNO, entropy proxies, with explanations.
- Implement extension points and schemas now, but do not implement ML logic yet.

### 1.3 Success criteria
A user can:
- Create a project, add molecules, add conformers.
- Upload XYZ and Cube files for a conformer, or import from ORCA or PySCF.
- Browse datasets, render an isosurface, adjust iso and opacity, toggle sign.
- Select orbitals into active space and see CAS summary and warnings.
- Use compare view side by side and overlay.
- Use the Config Wizard to propose and apply an active space.
- Export a reproducible HTML report with images and settings.
- Run locally with Docker Compose and in dev mode.

---

## 2) Scope and milestones

### Milestone 1: Multi molecule and conformer foundation
- Backend data model and API for Projects, Molecules, Conformers.
- Frontend navigation and workspace switching.

### Milestone 2: Generalize orbitals into VolumetricDataset
- Unify orbitals and other volumetrics under a single dataset model.
- Viewer and mesh generation operate on dataset_id.

### Milestone 3: Viewer and controls
- Single view rendering.
- Controls: iso, sign mode, opacity, show atoms and bonds.

### Milestone 4: Compare view
- Side by side compare.
- Overlay compare with independent iso and opacity.

### Milestone 5: Active space and sanity checks
- Active space selection and persistence.
- Sanity checks endpoint and UI.

### Milestone 6: Imports from ORCA and PySCF
- ORCA import pipeline.
- PySCF import pipeline.

### Milestone 7: Config Wizard integration
- Locate existing wizard implementation and wrap it behind API.
- Implement wizard frontend using real endpoints.
- Apply wizard output to active space.

### Milestone 8: Reports
- HTML report generation.
- Optional PDF generation.

---

## 3) Default technical decisions

### 3.1 Frontend
- React + TypeScript + Vite
- UI framework: MUI (Material UI)
- 3D: react-three-fiber + drei
- State: Zustand
- Data fetching: TanStack Query
- Routing: React Router

### 3.2 Backend
- Python 3.11+
- FastAPI
- Pydantic v2
- Uvicorn
- Numpy
- Marching cubes: scikit-image preferred, PyMCubes acceptable

### 3.3 Storage
- Local filesystem storage under `data/` within repo or configured path.
- Metadata in SQLite preferred. JSON is acceptable only if robust and versioned.

### 3.4 Mesh transport format
- glTF binary (.glb) preferred.
- If JSON mesh transport is used, compress with gzip and implement HTTP caching.

---

## 4) Core concepts and data model

### 4.1 Key concept
Generalize orbitals into a unified entity: **VolumetricDataset**.

Everything rendered as an isosurface is a dataset.

### 4.2 Entities

#### Project
- id, name, created_at

#### MoleculeEntry
- id
- project_id
- name
- created_at

#### Conformer
- id
- molecule_id
- label
- geometry_source: xyz | orca | pyscf | other
- atoms: list of {element, x, y, z}
- bonds: list of {i, j}
- metadata (optional):
  - charge
  - multiplicity
  - total_electrons (can be derived)
  - method, basis, program_version
  - file_hashes and provenance
- created_at

#### VolumetricDataset
- id
- conformer_id
- type enum:
  - orbital
  - electron_density
  - spin_density
  - difference_density
  - nto
- label: examples MO98, rho, spin, delta_rho, NTO 3,
- source_format: cube | generated
- cube_filename (if stored as cube)
- grid metadata:
  - origin
  - axis vectors
  - dims
- stats:
  - min, max, mean, std, max_abs
- orbital metadata optional:
  - mo_index
  - energy_hartree
  - occupation
  - symmetry_label

#### Mesh cache
- dataset_id
- iso_value
- sign_mode: pos | neg | both
- mesh_path
- created_at

#### ActiveSpaceSelection
- conformer_id
- selected_dataset_ids: ordered list
- updated_at

#### CompareViewPreset (optional)
- conformer_id
- mode: side_by_side | overlay
- left_dataset_id
- right_dataset_id
- left_settings: {iso, sign_mode, opacity}
- right_settings: {iso, sign_mode, opacity}
- updated_at

#### WizardRun (optional)
- id
- conformer_id
- input_params_json
- output_groups_json
- proposed_active_space_dataset_ids
- created_at

#### ReportArtifact
- id
- conformer_id
- format: html | pdf
- file_path
- report_spec_json
- created_at

---

## 5) Storage layout

```
data/
  projects/<project_id>/
    molecules/<molecule_id>/
      conformers/<conformer_id>/
        geometry/
          geometry.xyz
        volumetrics/
          <dataset_id>/
            data.cube
            meta.json
        cache/
          meshes/
            <dataset_id>/
              <hash>.glb
        reports/
          <report_id>/
            report.html
            report.pdf
            assets/
              figures/
```

Rules:
- Treat uploads as untrusted.
- Restrict stored paths to within the conformer directory.
- Sanitize filenames.

---

## 6) File formats and parsing requirements

### 6.1 XYZ parsing
- Standard XYZ:
  - line 1: atom count
  - line 2: comment
  - subsequent: element x y z
- Validate atom count and formatting.
- Units: Angstrom throughout MVP.

### 6.2 Cube parsing
- Gaussian cube format:
  - 2 comment lines
  - atom_count and origin
  - 3 grid lines: dims and axis vectors
  - atom lines: atomic_number, charge, x, y, z
  - scalar field values
- Must support large files:
  - stream read
  - numpy arrays
- Validate:
  - dims > 1
  - total values match dims product
- Compute summary stats.

### 6.3 Dataset naming rules
- Derive labels from filenames when possible:
  - mo_098.cube -> MO98
  - MO98.cube -> MO98
- For density types, detect via filename hints when possible:
  - rho, density, spin, diff, nto
- If detection fails, use sequential labeling with type prefix.

---

## 7) Rendering requirements

### 7.1 Scene requirements
- 3D viewport with orbit controls, pan, zoom.
- Optional axes helper toggle.
- Lighting that looks professional by default.
- Atoms: spheres with covalent radii scaling.
- Bonds: cylinders using heuristic bond detection.

### 7.2 Bond heuristic
Bond exists if:
- distance < 1.2 * (r_cov(i) + r_cov(j))

Maintain a covalent radii table for common elements. If unknown, skip bonds for that atom.

### 7.3 Isosurface generation
- Use marching cubes on dataset scalar field at iso threshold.
- Sign modes:
  - pos: iso = +t
  - neg: iso = -t
  - both: generate both
- Convert vertices from grid coords to world coords using cube origin and axis vectors.
- Normals: use marching cubes output or compute.

### 7.4 Performance and caching
- Cache generated meshes per key:
  - dataset_id + iso_value + sign_mode
- Store cached mesh on disk.
- Return HTTP caching headers:
  - ETag based on request key and underlying cube hash
  - Support conditional requests.

### 7.5 Iso controls behavior
- Default iso range:
  - derive from max_abs
  - default min = 0.01 * max_abs, max = 0.5 * max_abs
- Update mesh request on slider release to avoid spamming.
- If needed, provide Apply button.

---

## 8) Backend API specification

All endpoints under `/api`.

### 8.1 Health
- `GET /api/health`
  - returns {status: "ok"}

### 8.2 Projects
- `POST /api/projects`
  - body: {name}
  - returns {id, name, created_at}
- `GET /api/projects`
  - returns list
- `GET /api/projects/{project_id}`
  - returns metadata

### 8.3 Molecules
- `POST /api/projects/{project_id}/molecules`
  - body: {name}
  - returns {molecule_id, name}
- `GET /api/projects/{project_id}/molecules`
  - returns list

### 8.4 Conformers
- `POST /api/molecules/{molecule_id}/conformers`
  - body: {label}
  - returns {conformer_id, label}
- `GET /api/molecules/{molecule_id}/conformers`
  - returns list

### 8.5 Upload geometry and volumetrics

#### XYZ upload
- `POST /api/conformers/{conformer_id}/upload/xyz`
  - multipart file
  - returns molecule summary {atom_count, elements}

#### Cube upload
- `POST /api/conformers/{conformer_id}/upload/cubes`
  - multipart multiple files
  - returns list of dataset metadata {dataset_id, type, label, stats}

### 8.6 Molecule geometry
- `GET /api/conformers/{conformer_id}/geometry`
  - returns atoms and bonds and conformer metadata

### 8.7 Datasets
- `GET /api/conformers/{conformer_id}/datasets`
  - query filters: type, search
  - returns list
- `GET /api/datasets/{dataset_id}`
  - returns metadata

### 8.8 Mesh
- `POST /api/datasets/{dataset_id}/mesh`
  - body: {iso_value: float, sign_mode: "pos"|"neg"|"both"}
  - returns glb
  - includes caching headers

### 8.9 Active space
- `GET /api/conformers/{conformer_id}/active-space`
  - returns {selected_dataset_ids: []}
- `PUT /api/conformers/{conformer_id}/active-space`
  - body: {selected_dataset_ids: []}
  - returns same

### 8.10 Active space sanity checks
- `POST /api/conformers/{conformer_id}/active-space/check`
  - body: {selected_dataset_ids: []}
  - returns:
    - cas: {n_electrons, n_orbitals}
    - warnings: [{code, message}]
    - info: [{code, message}]
    - derived: {total_electrons?, charge?, multiplicity?}

Rules:
- If total electron count is unknown, compute from atomic numbers minus charge if available.
- If charge unknown, return warnings and perform checks that do not require it.
- CAS orbitals count:
  - n_orbitals = number of selected orbitals in the active space
- CAS electrons:
  - if occupations exist: derive electrons from occupations of selected orbitals
  - else: require user input or report as unknown and warn
- Warn about duplicates, inconsistent types, and selection issues.

### 8.11 Compare view preset (optional)
- `GET /api/conformers/{conformer_id}/compare-preset`
- `PUT /api/conformers/{conformer_id}/compare-preset`

### 8.12 Imports

#### ORCA import
- `POST /api/molecules/{molecule_id}/conformers/import/orca`
  - multipart upload: zip of ORCA run directory or multiple files
  - expected inputs:
    - .gbw and optional .out, .inp
  - import parameters:
    - max_orbitals
    - orbital_range
    - include_densities
    - include_ntos
  - behavior:
    - extract geometry and metadata where possible
    - generate cubes where possible
    - register datasets with stable labels
  - strict rule:
    - if required tool (for example orca_plot) is missing, return clear error
    - never silently succeed with incomplete output

#### PySCF import
- `POST /api/molecules/{molecule_id}/conformers/import/pyscf`
  - multipart upload: zip or structured export
  - import parameters:
    - max_orbitals
    - orbital_range
    - include_densities
    - include_ntos
  - behavior:
    - generate cubes using PySCF utilities
    - extract energies and occupations when available
    - register datasets

### 8.13 Config Wizard integration
The wizard is already implemented in the repo. You must reuse it and expose it through API.

- `GET /api/conformers/{conformer_id}/wizard/defaults`
  - returns default parameters (from wizard if possible)

- `POST /api/conformers/{conformer_id}/wizard/run`
  - body: wizard parameters (match existing wizard)
  - returns:
    - groups: [{name, dataset_ids}]
    - proposed_active_space_dataset_ids: []
    - optional diagnostics if wizard provides them

- `POST /api/conformers/{conformer_id}/wizard/apply`
  - body: {selected_dataset_ids: []}
  - behavior:
    - store to conformer active space
    - return updated active space

Important:
- Implement these endpoints as a thin adapter around existing wizard code.
- Do not duplicate wizard business logic.
- If wizard expects config files or directories, backend must generate them in a project local path.

### 8.14 Reports
- `POST /api/conformers/{conformer_id}/reports`
  - body: ReportSpec
  - returns {report_id, format, download_url}
- `GET /api/reports/{report_id}/download`
  - streams html or pdf

#### ReportSpec contract
ReportSpec must include:
- conformer_id
- selected_dataset_ids
- viewer_settings:
  - single view settings
  - compare view settings if used
- active_space:
  - selected_dataset_ids
  - cas summary
  - warnings
- provenance:
  - input file hashes
  - import tool versions
  - timestamps
- figures:
  - base64 PNG snapshots produced by frontend for:
    - single view
    - compare view if active
    - optionally orbital browser view
For reliability, prefer frontend snapshots.

---

## 9) Frontend requirements

### 9.1 Navigation and routes
- `/` Home: project list and create project
- `/project/:projectId` Project: molecules list and create molecule
- `/project/:projectId/molecule/:moleculeId` Molecule: conformers list and create conformer
- `/project/:projectId/molecule/:moleculeId/conformer/:conformerId` Workspace
- `/project/:projectId/molecule/:moleculeId/conformer/:conformerId/wizard` Config Wizard

### 9.2 Workspace layout
- Header: breadcrumbs Project > Molecule > Conformer
- Left panel:
  - XYZ upload
  - Cube upload
  - ORCA import
  - PySCF import
  - dataset filters
- Center:
  - Viewer tabs:
    - Single view
    - Compare view
- Right panel:
  - Dataset browser
  - Active Space panel
  - Sanity checks summary

### 9.3 Dataset browser
- Filter by type and search by label.
- Selecting a dataset sets it as current in viewer.
- For orbitals:
  - Add to Active Space button
- For densities and other types:
  - do not add to active space unless explicitly supported
- Show dataset metadata:
  - type, label
  - stats
  - for orbitals: energy, occupation if present

### 9.4 Viewer features
- Render atoms and bonds.
- Render one dataset in single view.
- Controls:
  - iso slider
  - sign mode radio buttons
  - opacity slider
  - show atoms, show bonds toggles
- For signed datasets:
  - sign mode enabled
- For unsigned datasets:
  - sign mode hidden or disabled

### 9.5 Compare view
Mode switch:
- Side by side:
  - Two independent viewers.
  - Optional synchronize camera toggle.
- Overlay:
  - One viewer with two datasets rendered.
  - Independent iso and opacity per dataset.
  - Distinct colors and a legend identifying A and B.
- Compare mode must work for any dataset types.

### 9.6 Active Space panel
- Show selected orbitals as ordered chips or cards.
- Each entry:
  - label
  - remove button
  - view button
- Clear button clears selection.
- Persist on every change:
  - PUT active space
- Run sanity checks on every change:
  - POST /active-space/check
- Display:
  - CAS(n, m)
  - warnings and info in-line, non-blocking

### 9.7 Config Wizard page
- Must be a real integration using wizard endpoints.
- UI:
  - parameters form populated from defaults endpoint
  - Run Wizard button calls run endpoint
  - Show groups and proposed active space
  - Apply button sends selection to wizard apply endpoint
  - After apply, navigate back to workspace and show updated active space

### 9.8 Reports UI
- Export report button
- Gather:
  - current selection and settings
  - sanity check results
  - provenance shown to user
- Capture viewer canvas snapshots to PNG
- Send ReportSpec to backend
- Provide download link for generated report

### 9.9 State and data flow
- Backend is source of truth for:
  - projects, molecules, conformers
  - datasets
  - active space
  - wizard results
- Use TanStack Query for server state caching.
- Use Zustand for local viewer state:
  - selected dataset ids for single and compare
  - iso values, sign mode, opacity
- Error handling:
  - show snackbars for errors
  - continue processing other uploads if one cube fails

---

## 10) Engineering requirements

### 10.1 Code quality
- TypeScript strict mode.
- Python type hints throughout backend.
- Linting:
  - frontend: eslint + prettier
  - backend: ruff + mypy (or pyright)

### 10.2 Testing
- Backend: pytest
  - XYZ and Cube parser tests with fixtures
  - mesh generation tests on small cube fixture
  - sanity checks tests
  - wizard adapter tests with mocked wizard if needed
- Frontend:
  - minimal smoke tests with Playwright or component tests
  - verify navigation and rendering does not crash

### 10.3 Performance limits and robustness
- Configurable limits:
  - max upload size per file
  - max number of datasets per conformer
- Avoid loading huge arrays into memory twice.
- Cache meshes and use conditional requests.
- Make mesh generation cancellation aware where possible to avoid overload.

### 10.4 Security basics
- Restrict upload extensions to .xyz and .cube where relevant.
- For zip imports, validate and avoid path traversal.
- Sanitize filenames and enforce storage root.
- CORS configured for dev.

---

## 11) Repo structure (monorepo)

```
active-space-studio/
  README.md
  docker-compose.yml
  backend/
    pyproject.toml
    src/app/
      main.py
      api/
      models/
      storage/
      parsers/
      services/
        mesh/
        imports/
        wizard/
        reports/
        sanity_checks/
    tests/
  frontend/
    package.json
    vite.config.ts
    src/
      app/
      routes/
      components/
      state/
      api/
```

Important:
- Integrate existing wizard code by importing it or vendoring it into backend services while preserving functionality and authorship.
- Do not duplicate wizard logic.

---

## 12) Implementation details

### 12.1 Mesh generation algorithm
- scikit-image `measure.marching_cubes` on 3D scalar field array.
- Convert vertices to world coordinates.
- For sign_mode both: generate two meshes and return as a single glTF with two nodes.

### 12.2 Dataset type handling
- Orbital and difference density: signed, support sign_mode.
- Electron density and spin density:
  - spin density can be signed, treat as signed if values can be negative.
  - electron density is typically unsigned, hide sign_mode.

### 12.3 Import cube explosion control
For ORCA and PySCF imports, support parameters:
- max_orbitals
- orbital_range
- include_densities
- include_ntos

Default behavior:
- If orbitals count is modest, import all.
- If too large, require a range selection in UI and enforce sensible defaults.

---

## 13) Deferred ML suggestions (extension points only)
- Backend endpoint with stable schema:
  - `POST /api/conformers/{conformer_id}/suggest-active-space`
  - returns:
    - suggestions: [{rank, dataset_ids, method, explanation, scores}]
  - for now return empty list, but keep schema.
- Frontend Suggestions panel exists behind feature flag and can display results later.

---

## 14) Delivery checklist

- `docker compose up` starts backend and frontend.
- Create project, molecule, conformer.
- Upload XYZ and cubes, datasets appear and render.
- Viewer controls work.
- Compare view works in side by side and overlay.
- Active space selection works, persists, shows CAS and warnings.
- ORCA and PySCF import endpoints exist and are functional or return clear dependency errors.
- Config Wizard page runs and applies active space.
- Report export generates HTML and download works.
- Tests pass and README documents everything.

---

## 15) Iteration protocol
When you finish each milestone, produce:
1. Summary of what is implemented.
2. Files created or changed.
3. Exact run instructions.
4. Manual test steps.
5. Assumptions and known limitations.

If anything is ambiguous, choose a sensible default and document it under README > Assumptions.
