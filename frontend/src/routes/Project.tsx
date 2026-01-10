import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Box,
  Button,
  Container,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";

import { apiGet, apiPost } from "../api/client";
import { Molecule, Project } from "../api/types";

export function ProjectPage() {
  const { projectId } = useParams();
  const [name, setName] = useState("");
  const queryClient = useQueryClient();
  const { data: project } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => apiGet<Project>(`/api/projects/${projectId}`),
    enabled: !!projectId,
  });
  const { data: molecules } = useQuery({
    queryKey: ["molecules", projectId],
    queryFn: () => apiGet<Molecule[]>(`/api/projects/${projectId}/molecules`),
    enabled: !!projectId,
  });

  const mutation = useMutation({
    mutationFn: () => apiPost<Molecule>(`/api/projects/${projectId}/molecules`, { name }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["molecules", projectId] });
      setName("");
    },
  });

  return (
    <Container maxWidth="md" sx={{ py: 6 }}>
      <Stack spacing={4}>
        <Box>
          <Typography variant="h4">{project?.name}</Typography>
          <Typography variant="subtitle2" color="text.secondary">
            Project overview
          </Typography>
        </Box>
        <Paper sx={{ p: 3 }}>
          <Stack spacing={2}>
            <Typography variant="h6">Add molecule</Typography>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField
                label="Molecule name"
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
            Molecules
          </Typography>
          <Stack spacing={2}>
            {molecules?.map((molecule) => (
              <Paper key={molecule.id} variant="outlined" sx={{ p: 2 }}>
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Typography>{molecule.name}</Typography>
                  <Button
                    component={Link}
                    to={`/project/${projectId}/molecule/${molecule.id}`}
                    variant="outlined"
                  >
                    Open
                  </Button>
                </Stack>
              </Paper>
            ))}
            {!molecules?.length && <Typography color="text.secondary">No molecules yet.</Typography>}
          </Stack>
        </Paper>
      </Stack>
    </Container>
  );
}
