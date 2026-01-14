import { useEffect, useMemo, useRef, useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Box,
  Button,
  Chip,
  Divider,
  FormControl,
  FormControlLabel,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Slider,
  Stack,
  Switch,
  Tab,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import { useTheme } from "@mui/material/styles";

import { apiGet, apiPost, apiPut, apiUpload } from "../api/client";
import {
  ActiveSpace,
  ActiveSpaceCheckResult,
  Atom,
  Bond,
  Dataset,
  Molecule,
  Project,
  Conformer,
} from "../api/types";
import { Viewer } from "../components/Viewer";
import { useViewerStore } from "../state/viewer";

export function WorkspacePage() {
  const theme = useTheme();
  const { projectId, moleculeId, conformerId } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState(0);
  const [filterType, setFilterType] = useState("");
  const [search, setSearch] = useState("");
  const [reportUrl, setReportUrl] = useState<string | null>(null);
  const compareScrollRef = useRef<HTMLDivElement | null>(null);

  const viewer = useViewerStore();

  const { data: project } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => apiGet<Project>(`/api/projects/${projectId}`),
    enabled: !!projectId,
  });

  const { data: molecule } = useQuery({
    queryKey: ["molecule", moleculeId],
    queryFn: () => apiGet<Molecule>(`/api/molecules/${moleculeId}`),
    enabled: !!moleculeId,
  });

  const { data: conformer } = useQuery({
    queryKey: ["conformer", conformerId],
    queryFn: () => apiGet<Conformer>(`/api/conformers/${conformerId}`),
    enabled: !!conformerId,
  });

  const { data: geometry } = useQuery({
    queryKey: ["geometry", conformerId],
    queryFn: () => apiGet<{ atoms: Atom[]; bonds: Bond[]; metadata: Record<string, unknown> }>(`/api/conformers/${conformerId}/geometry`),
    enabled: !!conformerId,
  });

  const { data: datasets } = useQuery({
    queryKey: ["datasets", conformerId],
    queryFn: () => apiGet<{ datasets: Dataset[] }>(`/api/conformers/${conformerId}/datasets`),
    enabled: !!conformerId,
  });

  const { data: activeSpace } = useQuery({
    queryKey: ["active-space", conformerId],
    queryFn: () => apiGet<ActiveSpace>(`/api/conformers/${conformerId}/active-space`),
    enabled: !!conformerId,
  });

  const [sanity, setSanity] = useState<ActiveSpaceCheckResult | null>(null);

  const activeSpaceMutation = useMutation({
    mutationFn: (payload: ActiveSpace) => apiPut<ActiveSpace>(`/api/conformers/${conformerId}/active-space`, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["active-space", conformerId] });
    },
  });

  useEffect(() => {
    if (!activeSpace) return;
    apiPost<ActiveSpaceCheckResult>(`/api/conformers/${conformerId}/active-space/check`, activeSpace)
      .then(setSanity)
      .catch(() => setSanity(null));
  }, [activeSpace, conformerId]);

  const uploadXyz = useMutation({
    mutationFn: (file: File) => {
      const data = new FormData();
      data.append("file", file);
      return apiUpload(`/api/conformers/${conformerId}/upload/xyz`, data);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["geometry", conformerId] }),
  });

  const uploadCubes = useMutation({
    mutationFn: (files: FileList) => {
      const data = new FormData();
      Array.from(files).forEach((file) => data.append("files", file));
      return apiUpload(`/api/conformers/${conformerId}/upload/cubes`, data);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["datasets", conformerId] }),
  });

  const filteredDatasets = useMemo(() => {
    const list = datasets?.datasets ?? [];
    return list.filter((dataset) => {
      const matchesType = filterType ? dataset.type === filterType : true;
      const matchesSearch = search ? dataset.label.toLowerCase().includes(search.toLowerCase()) : true;
      return matchesType && matchesSearch;
    });
  }, [datasets, filterType, search]);

  const duplicateLabels = useMemo(() => {
    const counts = new Map<string, number>();
    filteredDatasets.forEach((dataset) => {
      counts.set(dataset.label, (counts.get(dataset.label) ?? 0) + 1);
    });
    return counts;
  }, [filteredDatasets]);

  const selectedDataset = datasets?.datasets.find((dataset) => dataset.id === viewer.selectedDatasetId) || null;
  const isoMin = 0.001;
  const isoMax = selectedDataset?.stats?.max_abs ? selectedDataset.stats.max_abs * 0.5 : 0.2;
  const formatIso = (value: number) => value.toFixed(3);

  const handleAddActiveSpace = (dataset: Dataset) => {
    if (!activeSpace) return;
    if (dataset.type !== "orbital") return;
    if (activeSpace.selected_dataset_ids.includes(dataset.id)) return;
    activeSpaceMutation.mutate({
      selected_dataset_ids: [...activeSpace.selected_dataset_ids, dataset.id],
    });
  };

  const handleRemoveActiveSpace = (datasetId: string) => {
    if (!activeSpace) return;
    activeSpaceMutation.mutate({
      selected_dataset_ids: activeSpace.selected_dataset_ids.filter((id) => id !== datasetId),
    });
  };

  const handleClearActiveSpace = () => {
    activeSpaceMutation.mutate({ selected_dataset_ids: [] });
  };

  const exportReport = async () => {
    if (!conformerId || !activeSpace) return;
    const canvases = Array.from(document.querySelectorAll("canvas"));
    const figures: Record<string, string> = {};
    canvases.forEach((canvas, idx) => {
      const dataUrl = canvas.toDataURL("image/png");
      figures[idx === 0 ? "single_view" : `compare_view_${idx}`] = dataUrl.split(",")[1];
    });
    const response = await apiPost<{ download_url: string }>(`/api/conformers/${conformerId}/reports`, {
      conformer_id: conformerId,
      selected_dataset_ids: activeSpace.selected_dataset_ids,
      viewer_settings: {
        single: {
          dataset_id: viewer.selectedDatasetId,
          iso_value: viewer.isoValue,
          sign_mode: viewer.signMode,
          opacity: viewer.opacity,
        },
        compare: {
          mode: viewer.compareMode,
          left_dataset_id: viewer.compareLeftId,
          right_dataset_id: viewer.compareRightId,
          left: {
            iso: viewer.compareLeftIso,
            opacity: viewer.compareLeftOpacity,
            sign_mode: viewer.compareLeftSignMode,
          },
          right: {
            iso: viewer.compareRightIso,
            opacity: viewer.compareRightOpacity,
            sign_mode: viewer.compareRightSignMode,
          },
        },
      },
      active_space: {
        selected_dataset_ids: activeSpace.selected_dataset_ids,
        sanity: sanity,
      },
      provenance: {
        project: project?.name || projectId,
        molecule: molecule?.name || moleculeId,
        conformer: conformer?.label || conformerId,
      },
      figures,
    });
    setReportUrl(response.download_url);
  };

  return (
    <Box sx={{ display: "grid", gridTemplateColumns: "260px 1fr 320px", minHeight: "100vh" }}>
      <Box
        sx={{
          p: 2,
          borderRight: `1px solid ${theme.palette.divider}`,
          background: theme.palette.background.paper,
        }}
      >
        <Typography variant="subtitle2" color="text.secondary">
          Project
        </Typography>
        <Typography variant="h6" gutterBottom>
          {project?.name || projectId}
        </Typography>
        <Typography variant="subtitle2" color="text.secondary">
          Molecule
        </Typography>
        <Typography variant="h6" gutterBottom>
          {molecule?.name || moleculeId}
        </Typography>
        <Typography variant="subtitle2" color="text.secondary">
          Conformer
        </Typography>
        <Typography variant="h6">{conformer?.label || conformerId}</Typography>
        <Divider sx={{ my: 2 }} />
        <Stack spacing={2}>
          <Button component={Link} to={`/project/${projectId}`} variant="outlined">
            Back to project
          </Button>
          <Button
            component={Link}
            to={`/project/${projectId}/molecule/${moleculeId}/conformer/${conformerId}/wizard`}
            variant="contained"
          >
            Config Wizard
          </Button>
          <Button variant="outlined" onClick={() => navigate(0)}>
            Refresh
          </Button>
          <Button variant="outlined" onClick={exportReport}>
            Export HTML Report
          </Button>
          {reportUrl && (
            <Button component="a" href={reportUrl} target="_blank" rel="noreferrer">
              Download Report
            </Button>
          )}
        </Stack>
        <Divider sx={{ my: 2 }} />
        <Stack spacing={2}>
          <Typography variant="subtitle2">Upload XYZ</Typography>
          <Button variant="outlined" component="label">
            Select XYZ
            <input
              type="file"
              hidden
              accept=".xyz"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) uploadXyz.mutate(file);
              }}
            />
          </Button>
          <Typography variant="subtitle2">Upload Cube files</Typography>
          <Button variant="outlined" component="label">
            Select Cube(s)
            <input
              type="file"
              hidden
              accept=".cube"
              multiple
              onChange={(event) => {
                if (event.target.files) uploadCubes.mutate(event.target.files);
              }}
            />
          </Button>
          <Typography variant="subtitle2">Imports</Typography>
          <Button variant="outlined" disabled>
            ORCA import (backend required)
          </Button>
          <Button variant="outlined" disabled>
            PySCF import (backend required)
          </Button>
        </Stack>
      </Box>

      <Box sx={{ p: 2 }}>
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="h5" gutterBottom>
            Workspace
          </Typography>
          <Tabs value={tab} onChange={(_, value) => setTab(value)}>
            <Tab label="Single View" />
            <Tab label="Compare View" />
          </Tabs>
        </Paper>
        <Paper sx={{ p: 2, height: "70vh", display: "flex", flexDirection: "column" }}>
          {tab === 0 && (
            <Viewer
              datasetId={viewer.selectedDatasetId}
              isoValue={viewer.isoValue}
              signMode={viewer.signMode}
              opacity={viewer.opacity}
              showAtoms={viewer.showAtoms}
              showBonds={viewer.showBonds}
              atoms={geometry?.atoms ?? []}
              bonds={geometry?.bonds ?? []}
              grid={selectedDataset?.grid ?? null}
            />
          )}
          {tab === 1 && (
            <Box
              ref={compareScrollRef}
              sx={{
                flex: 1,
                overflowY: "auto",
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
                gap: 2,
                pr: 1,
              }}
            >
              {(datasets?.datasets ?? []).map((dataset) => (
                <DatasetTile
                  key={dataset.id}
                  dataset={dataset}
                  atoms={geometry?.atoms ?? []}
                  bonds={geometry?.bonds ?? []}
                  isoValue={viewer.isoValue}
                  signMode={viewer.signMode}
                  opacity={viewer.opacity}
                  showAtoms={viewer.showAtoms}
                  showBonds={viewer.showBonds}
                  scrollRoot={compareScrollRef}
                />
              ))}
              {!datasets?.datasets.length && <Typography color="text.secondary">No datasets found.</Typography>}
            </Box>
          )}
        </Paper>
      </Box>

      <Box
        sx={{
          p: 2,
          borderLeft: `1px solid ${theme.palette.divider}`,
          background: theme.palette.background.paper,
        }}
      >
        <Stack spacing={2}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="subtitle1" gutterBottom>
              Viewer Controls
            </Typography>
            <Stack spacing={2}>
              <Typography variant="caption">Iso value</Typography>
              <Slider
                value={viewer.isoValue}
                min={isoMin}
                max={isoMax}
                step={0.001}
                valueLabelDisplay="auto"
                valueLabelFormat={formatIso}
                onChange={(_, value) => viewer.setIsoValue(value as number)}
              />
              <Typography variant="caption" color="text.secondary">
                {formatIso(isoMin)}–{formatIso(isoMax)} (current {formatIso(viewer.isoValue)})
              </Typography>
              <Typography variant="caption">Opacity</Typography>
              <Slider value={viewer.opacity} min={0.1} max={1} step={0.05} onChange={(_, value) => viewer.setOpacity(value as number)} />
              <FormControl fullWidth size="small">
                <InputLabel>Sign</InputLabel>
                <Select value={viewer.signMode} label="Sign" onChange={(event) => viewer.setSignMode(event.target.value as any)}>
                  <MenuItem value="pos">Positive</MenuItem>
                  <MenuItem value="neg">Negative</MenuItem>
                  <MenuItem value="both">Both</MenuItem>
                </Select>
              </FormControl>
              <FormControlLabel control={<Switch checked={viewer.showAtoms} onChange={viewer.toggleAtoms} />} label="Show atoms" />
              <FormControlLabel control={<Switch checked={viewer.showBonds} onChange={viewer.toggleBonds} />} label="Show bonds" />
            </Stack>
          </Paper>
          <Paper sx={{ p: 2 }}>
            <Typography variant="subtitle1" gutterBottom>
              Dataset Browser
            </Typography>
            <Stack spacing={2}>
              <FormControl fullWidth size="small">
                <InputLabel>Type</InputLabel>
                <Select value={filterType} label="Type" onChange={(event) => setFilterType(event.target.value)}>
                  <MenuItem value="">All</MenuItem>
                  <MenuItem value="orbital">Orbital</MenuItem>
                  <MenuItem value="electron_density">Electron density</MenuItem>
                  <MenuItem value="spin_density">Spin density</MenuItem>
                  <MenuItem value="difference_density">Difference density</MenuItem>
                  <MenuItem value="nto">NTO</MenuItem>
                </Select>
              </FormControl>
              <TextField
                size="small"
                label="Search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
              <Stack spacing={1}>
                {filteredDatasets.map((dataset) => (
                  <Paper key={dataset.id} variant="outlined" sx={{ p: 1.5 }}>
                    <Stack spacing={1}>
                      <Typography variant="subtitle2">
                        {dataset.label}
                        {duplicateLabels.get(dataset.label) && duplicateLabels.get(dataset.label)! > 1 ? ` (${dataset.id.slice(0, 6)})` : ""}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {dataset.type}
                      </Typography>
                      {dataset.stats?.max_abs !== undefined && dataset.stats.max_abs !== null && (
                        <Typography variant="caption" color="text.secondary">
                          max |value|: {dataset.stats.max_abs.toFixed(3)}
                        </Typography>
                      )}
                      {dataset.orbital?.energy_hartree != null && (
                        <Typography variant="caption" color="text.secondary">
                          energy: {dataset.orbital.energy_hartree.toFixed(4)} Eh
                        </Typography>
                      )}
                      {dataset.orbital?.occupation != null && (
                        <Typography variant="caption" color="text.secondary">
                          occ: {dataset.orbital.occupation}
                        </Typography>
                      )}
                      <Stack direction="row" spacing={1}>
                        <Button
                          size="small"
                          variant={viewer.selectedDatasetId === dataset.id ? "contained" : "outlined"}
                          onClick={() => viewer.setSelectedDatasetId(dataset.id)}
                        >
                          View
                        </Button>
                        {dataset.type === "orbital" && (
                          <Button size="small" variant="outlined" onClick={() => handleAddActiveSpace(dataset)}>
                            Add to Active Space
                          </Button>
                        )}
                      </Stack>
                    </Stack>
                  </Paper>
                ))}
                {!filteredDatasets.length && <Typography color="text.secondary">No datasets found.</Typography>}
              </Stack>
            </Stack>
          </Paper>
          <Paper sx={{ p: 2 }}>
            <Typography variant="subtitle1" gutterBottom>
              Active Space
            </Typography>
            <Stack spacing={1}>
              {activeSpace?.selected_dataset_ids.map((datasetId) => {
                const dataset = datasets?.datasets.find((d) => d.id === datasetId);
                return (
                  <Chip
                    key={datasetId}
                    label={dataset?.label || datasetId}
                    onDelete={() => handleRemoveActiveSpace(datasetId)}
                    onClick={() => viewer.setSelectedDatasetId(datasetId)}
                  />
                );
              })}
              {!activeSpace?.selected_dataset_ids.length && (
                <Typography color="text.secondary">No active space selected.</Typography>
              )}
              <Button size="small" variant="outlined" onClick={handleClearActiveSpace}>
                Clear
              </Button>
            </Stack>
          </Paper>
          <Paper sx={{ p: 2 }}>
            <Typography variant="subtitle1" gutterBottom>
              Sanity Checks
            </Typography>
            {sanity ? (
              <Stack spacing={1}>
                <Typography variant="body2">
                  CAS({sanity.cas.n_electrons ?? "?"}, {sanity.cas.n_orbitals ?? 0})
                </Typography>
                {sanity.warnings.map((warning) => (
                  <Typography key={warning.code} color="error" variant="caption">
                    {warning.message}
                  </Typography>
                ))}
                {sanity.info.map((note) => (
                  <Typography key={note.code} color="text.secondary" variant="caption">
                    {note.message}
                  </Typography>
                ))}
              </Stack>
            ) : (
              <Typography color="text.secondary">No checks available.</Typography>
            )}
          </Paper>
        </Stack>
      </Box>
    </Box>
  );
}

function DatasetTile({
  dataset,
  atoms,
  bonds,
  isoValue,
  signMode,
  opacity,
  showAtoms,
  showBonds,
  scrollRoot,
}: {
  dataset: Dataset;
  atoms: Atom[];
  bonds: Bond[];
  isoValue: number;
  signMode: "pos" | "neg" | "both";
  opacity: number;
  showAtoms: boolean;
  showBonds: boolean;
  scrollRoot: React.MutableRefObject<HTMLDivElement | null>;
}) {
  const tileRef = useRef<HTMLDivElement | null>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const root = scrollRoot.current;
    const target = tileRef.current;
    if (!root || !target) return;
    const observer = new IntersectionObserver(
      ([entry]) => setVisible(entry.isIntersecting),
      { root, rootMargin: "200px" }
    );
    observer.observe(target);
    return () => observer.disconnect();
  }, [scrollRoot]);

  return (
    <Paper ref={tileRef} variant="outlined" sx={{ p: 1.5, height: 320 }}>
      <Stack spacing={1} sx={{ height: "100%" }}>
        <Typography variant="subtitle2">{dataset.label}</Typography>
        <Box sx={{ flex: 1, minHeight: 0 }}>
          {visible ? (
            <Viewer
              datasetId={dataset.id}
              isoValue={isoValue}
              signMode={signMode}
              opacity={opacity}
              showAtoms={showAtoms}
              showBonds={showBonds}
              atoms={atoms}
              bonds={bonds}
              grid={dataset.grid ?? null}
            />
          ) : (
            <Box
              sx={{
                height: "100%",
                borderRadius: 2,
                border: "1px dashed rgba(148, 163, 184, 0.5)",
                display: "grid",
                placeItems: "center",
                color: "text.secondary",
                fontSize: 12,
              }}
            >
              Preview loads on scroll
            </Box>
          )}
        </Box>
      </Stack>
    </Paper>
  );
}
