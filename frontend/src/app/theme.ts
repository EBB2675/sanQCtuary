import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    mode: "light",
    primary: {
      main: "#7c3aed",
    },
    secondary: {
      main: "#22d3ee",
    },
    background: {
      default: "#f8fafc",
      paper: "rgba(255, 255, 255, 0.88)",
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
          border: "1px solid rgba(15, 23, 42, 0.08)",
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
