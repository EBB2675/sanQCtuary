import { useEffect, useMemo, useState } from "react";
import { Box, CssBaseline, Paper, Stack, Switch, ThemeProvider, Typography, useMediaQuery } from "@mui/material";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { createAppTheme } from "./theme";
import { App } from "./App";

const queryClient = new QueryClient();
const STORAGE_KEY = "active-space-theme";

export function AppProviders() {
  const prefersDark = useMediaQuery("(prefers-color-scheme: dark)");
  const [mode, setMode] = useState<"light" | "dark">(() => {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored === "light" || stored === "dark") {
      return stored;
    }
    return prefersDark ? "dark" : "light";
  });
  const [manual, setManual] = useState(() => {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return stored === "light" || stored === "dark";
  });
  const theme = useMemo(() => createAppTheme(mode), [mode]);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", mode);
    window.localStorage.setItem(STORAGE_KEY, mode);
  }, [mode]);

  useEffect(() => {
    if (!manual) {
      setMode(prefersDark ? "dark" : "light");
    }
  }, [manual, prefersDark]);

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Box
          sx={{
            position: "fixed",
            top: 16,
            right: 16,
            zIndex: 1300,
          }}
        >
          <Paper sx={{ px: 2, py: 1 }}>
            <Stack direction="row" spacing={1} alignItems="center">
              <Typography variant="caption">Dark</Typography>
              <Switch
                size="small"
                checked={mode === "dark"}
                onChange={(event) => {
                  setManual(true);
                  setMode(event.target.checked ? "dark" : "light");
                }}
                inputProps={{ "aria-label": "Toggle dark mode" }}
              />
            </Stack>
          </Paper>
        </Box>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
