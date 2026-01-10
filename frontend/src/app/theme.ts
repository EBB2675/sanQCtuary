import { PaletteMode, createTheme } from "@mui/material/styles";

export const createAppTheme = (mode: PaletteMode) =>
  createTheme({
    palette: {
      mode,
      primary: {
        main: "#7c3aed",
      },
      secondary: {
        main: "#22d3ee",
      },
      background: {
        default: mode === "dark" ? "#050816" : "#f8fafc",
        paper: mode === "dark" ? "rgba(12, 16, 32, 0.78)" : "rgba(255, 255, 255, 0.88)",
      },
      text: {
        primary: mode === "dark" ? "#e5e7eb" : "#0f172a",
        secondary: mode === "dark" ? "#98a2b3" : "#475569",
      },
    },
    typography: {
      fontFamily: "'Inter', 'Space Grotesk', system-ui, -apple-system, 'Segoe UI', sans-serif",
      h1: {
        fontWeight: 600,
        letterSpacing: -1,
      },
      h2: {
        fontWeight: 600,
      },
      h3: {
        fontWeight: 600,
      },
      button: {
        fontWeight: 600,
        textTransform: "none",
      },
    },
    shape: {
      borderRadius: 12,
    },
    components: {
      MuiPaper: {
        styleOverrides: {
          root: {
            border: mode === "dark" ? "1px solid rgba(255, 255, 255, 0.08)" : "1px solid rgba(15, 23, 42, 0.08)",
            backdropFilter: "blur(10px)",
          },
        },
      },
      MuiButton: {
        styleOverrides: {
          root: {
            borderRadius: 999,
          },
        },
      },
    },
  });
