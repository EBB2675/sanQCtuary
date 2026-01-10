import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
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
import { Project } from "../api/types";

export function Home() {
  const [name, setName] = useState("");
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiGet<Project[]>("/api/projects"),
  });

  const mutation = useMutation({
    mutationFn: () => apiPost<Project>("/api/projects", { name }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setName("");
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
            Projects
          </Typography>
          <Stack spacing={2}>
            {data?.map((project) => (
              <Paper key={project.id} variant="outlined" sx={{ p: 2 }}>
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Typography>{project.name}</Typography>
                  <Button component={Link} to={`/project/${project.id}`} variant="outlined">
                    Open
                  </Button>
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
