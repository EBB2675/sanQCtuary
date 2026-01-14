import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import {
  Box,
  Button,
  Container,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";

import { apiDelete, apiGet, apiPost } from "../api/client";
import { Project, SampleEntry, SampleLoadResponse } from "../api/types";

export function Home() {
  const [name, setName] = useState("");
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiGet<Project[]>("/api/projects"),
  });
  const { data: samples } = useQuery({
    queryKey: ["samples"],
    queryFn: () => apiGet<SampleEntry[]>("/api/samples"),
  });

  const mutation = useMutation({
    mutationFn: () => apiPost<Project>("/api/projects", { name }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setName("");
    },
  });
  const deleteMutation = useMutation({
    mutationFn: (projectId: string) => apiDelete<{ status: string }>(`/api/projects/${projectId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });
  const sampleMutation = useMutation({
    mutationFn: (sampleId: string) => apiPost<SampleLoadResponse>(`/api/samples/${sampleId}/load`),
    onSuccess: (payload) => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      navigate(`/project/${payload.project_id}/molecule/${payload.molecule_id}/conformer/${payload.conformer_id}`);
    },
  });

  return (
    <Container maxWidth="md" sx={{ py: 6 }}>
      <Stack spacing={4}>
        <Box>
          <Typography variant="h3">Active Space Studio</Typography>
          <Typography variant="subtitle1" color="text.secondary">
            Multi-molecule workspace for volumetric datasets and active space selection.
          </Typography>
        </Box>
        <Paper sx={{ p: 3 }}>
          <Stack spacing={2}>
            <Typography variant="h6">Create a project</Typography>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField
                label="Project name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                fullWidth
              />
              <Button
                variant="contained"
                disabled={!name || mutation.isPending}
                onClick={() => mutation.mutate()}
              >
                Create
              </Button>
            </Stack>
          </Stack>
        </Paper>
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Sample projects
          </Typography>
          <Stack spacing={2}>
            {samples?.map((sample) => (
              <Paper key={sample.id} variant="outlined" sx={{ p: 2 }}>
                <Stack direction={{ xs: "column", sm: "row" }} spacing={2} alignItems="center">
                  <Box sx={{ flex: 1 }}>
                    <Typography>{sample.label}</Typography>
                    {sample.description && (
                      <Typography variant="body2" color="text.secondary">
                        {sample.description}
                      </Typography>
                    )}
                    <Typography variant="caption" color="text.secondary">
                      {sample.dataset_count} datasets
                    </Typography>
                  </Box>
                  <Button
                    variant="contained"
                    disabled={sampleMutation.isPending}
                    onClick={() => sampleMutation.mutate(sample.id)}
                  >
                    Create project
                  </Button>
                </Stack>
              </Paper>
            ))}
            {!samples?.length && <Typography color="text.secondary">No samples available.</Typography>}
          </Stack>
        </Paper>
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Projects
          </Typography>
          <Stack spacing={2}>
            {data?.map((project) => (
              <Paper key={project.id} variant="outlined" sx={{ p: 2 }}>
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Typography>{project.name}</Typography>
                  <Stack direction="row" spacing={1}>
                    <Button component={Link} to={`/project/${project.id}`} variant="outlined">
                      Open
                    </Button>
                    <Button
                      color="error"
                      variant="text"
                      disabled={deleteMutation.isPending}
                      onClick={() => {
                        if (window.confirm(`Delete project "${project.name}"? This cannot be undone.`)) {
                          deleteMutation.mutate(project.id);
                        }
                      }}
                    >
                      Delete
                    </Button>
                  </Stack>
                </Stack>
              </Paper>
            ))}
            {!data?.length && <Typography color="text.secondary">No projects yet.</Typography>}
          </Stack>
        </Paper>
      </Stack>
    </Container>
  );
}
