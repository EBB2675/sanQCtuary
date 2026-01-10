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
import { Conformer, Molecule } from "../api/types";

export function MoleculePage() {
  const { projectId, moleculeId } = useParams();
  const [label, setLabel] = useState("");
  const queryClient = useQueryClient();

  const { data: molecule } = useQuery({
    queryKey: ["molecule", moleculeId],
    queryFn: () => apiGet<Molecule>(`/api/molecules/${moleculeId}`),
    enabled: !!moleculeId,
  });

  const { data: conformers } = useQuery({
    queryKey: ["conformers", moleculeId],
    queryFn: () => apiGet<Conformer[]>(`/api/molecules/${moleculeId}/conformers`),
    enabled: !!moleculeId,
  });

  const mutation = useMutation({
    mutationFn: () => apiPost<Conformer>(`/api/molecules/${moleculeId}/conformers`, { label }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conformers", moleculeId] });
      setLabel("");
    },
  });

  return (
    <Container maxWidth="md" sx={{ py: 6 }}>
      <Stack spacing={4}>
        <Box>
          <Typography variant="h4">Conformers</Typography>
          <Typography variant="subtitle2" color="text.secondary">
            {molecule?.name || "Molecule"}
          </Typography>
        </Box>
        <Paper sx={{ p: 3 }}>
          <Stack spacing={2}>
            <Typography variant="h6">Add conformer</Typography>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField
                label="Conformer label"
                value={label}
                onChange={(event) => setLabel(event.target.value)}
                fullWidth
              />
              <Button
                variant="contained"
                disabled={!label || mutation.isPending}
                onClick={() => mutation.mutate()}
              >
                Create
              </Button>
            </Stack>
          </Stack>
        </Paper>
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Conformers
          </Typography>
          <Stack spacing={2}>
            {conformers?.map((conformer) => (
              <Paper key={conformer.id} variant="outlined" sx={{ p: 2 }}>
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Typography>{conformer.label}</Typography>
                  <Button
                    component={Link}
                    to={`/project/${projectId}/molecule/${moleculeId}/conformer/${conformer.id}`}
                    variant="outlined"
                  >
                    Open
                  </Button>
                </Stack>
              </Paper>
            ))}
            {!conformers?.length && <Typography color="text.secondary">No conformers yet.</Typography>}
          </Stack>
        </Paper>
      </Stack>
    </Container>
  );
}
