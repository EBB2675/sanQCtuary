import { useMemo, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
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
import { ActiveSpace } from "../api/types";

interface WizardDefaults {
  nel: number | null;
  norb: number | null;
  mult: number;
}

interface WizardRunResponse {
  groups: { name: string; dataset_ids: string[] }[];
  proposed_active_space_dataset_ids: string[];
}

export function WizardPage() {
  const { projectId, moleculeId, conformerId } = useParams();
  const navigate = useNavigate();
  const { data: defaults } = useQuery({
    queryKey: ["wizard-defaults", conformerId],
    queryFn: () => apiGet<WizardDefaults>(`/api/conformers/${conformerId}/wizard/defaults`),
    enabled: !!conformerId,
  });

  const [nel, setNel] = useState("");
  const [norb, setNorb] = useState("");
  const [mult, setMult] = useState("1");
  const [holeConstraints, setHoleConstraints] = useState("[]");
  const [particleConstraints, setParticleConstraints] = useState("[]");
  const [fullCiGroups, setFullCiGroups] = useState("[]");
  const [result, setResult] = useState<WizardRunResponse | null>(null);

  const payload = useMemo(() => {
    const safeParse = (value: string) => {
      try {
        return JSON.parse(value);
      } catch {
        return [];
      }
    };
    return {
      nel: Number(nel || defaults?.nel || 0),
      norb: Number(norb || defaults?.norb || 0),
      mult: Number(mult || defaults?.mult || 1),
      hole_constraints: safeParse(holeConstraints),
      particle_constraints: safeParse(particleConstraints),
      full_ci_groups: safeParse(fullCiGroups),
    };
  }, [nel, norb, mult, holeConstraints, particleConstraints, fullCiGroups, defaults]);

  const runMutation = useMutation({
    mutationFn: () => apiPost<WizardRunResponse>(`/api/conformers/${conformerId}/wizard/run`, payload),
    onSuccess: (data) => setResult(data),
  });

  const applyMutation = useMutation({
    mutationFn: (selected: string[]) =>
      apiPost<ActiveSpace>(`/api/conformers/${conformerId}/wizard/apply`, {
        selected_dataset_ids: selected,
      }),
    onSuccess: () => navigate(`/project/${projectId}/molecule/${moleculeId}/conformer/${conformerId}`),
  });

  return (
    <Container maxWidth="md" sx={{ py: 6 }}>
      <Stack spacing={4}>
        <Box>
          <Typography variant="h4">Config Wizard</Typography>
          <Typography variant="subtitle2" color="text.secondary">
            Build explicit configuration lists and propose active space selections.
          </Typography>
        </Box>
        <Paper sx={{ p: 3 }}>
          <Stack spacing={2}>
            <Typography variant="h6">Parameters</Typography>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField
                label="nel"
                value={nel}
                placeholder={defaults?.nel?.toString() || ""}
                onChange={(event) => setNel(event.target.value)}
                fullWidth
              />
              <TextField
                label="norb"
                value={norb}
                placeholder={defaults?.norb?.toString() || ""}
                onChange={(event) => setNorb(event.target.value)}
                fullWidth
              />
              <TextField
                label="mult"
                value={mult}
                onChange={(event) => setMult(event.target.value)}
                fullWidth
              />
            </Stack>
            <TextField
              label="Hole constraints (JSON)"
              value={holeConstraints}
              onChange={(event) => setHoleConstraints(event.target.value)}
              minRows={3}
              multiline
            />
            <TextField
              label="Particle constraints (JSON)"
              value={particleConstraints}
              onChange={(event) => setParticleConstraints(event.target.value)}
              minRows={3}
              multiline
            />
            <TextField
              label="Full CI groups (JSON)"
              value={fullCiGroups}
              onChange={(event) => setFullCiGroups(event.target.value)}
              minRows={3}
              multiline
            />
            <Stack direction="row" spacing={2}>
              <Button variant="contained" onClick={() => runMutation.mutate()}>
                Run Wizard
              </Button>
              <Button component={Link} to={`/project/${projectId}/molecule/${moleculeId}/conformer/${conformerId}`}>
                Back to workspace
              </Button>
            </Stack>
          </Stack>
        </Paper>
        {result && (
          <Paper sx={{ p: 3 }}>
            <Stack spacing={2}>
              <Typography variant="h6">Wizard Result</Typography>
              <Typography variant="subtitle2">Groups</Typography>
              {result.groups.map((group) => (
                <Typography key={group.name} variant="body2">
                  {group.name}: {group.dataset_ids.join(", ")}
                </Typography>
              ))}
              <Typography variant="subtitle2">Proposed Active Space</Typography>
              <Typography variant="body2">
                {result.proposed_active_space_dataset_ids.join(", ")}
              </Typography>
              <Button
                variant="contained"
                onClick={() => applyMutation.mutate(result.proposed_active_space_dataset_ids)}
              >
                Apply to Active Space
              </Button>
            </Stack>
          </Paper>
        )}
      </Stack>
    </Container>
  );
}
