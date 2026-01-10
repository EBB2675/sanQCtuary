import { Route, Routes } from "react-router-dom";
import { Home } from "../routes/Home";
import { ProjectPage } from "../routes/Project";
import { MoleculePage } from "../routes/Molecule";
import { WorkspacePage } from "../routes/Workspace";
import { WizardPage } from "../routes/Wizard";

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/project/:projectId" element={<ProjectPage />} />
      <Route path="/project/:projectId/molecule/:moleculeId" element={<MoleculePage />} />
      <Route
        path="/project/:projectId/molecule/:moleculeId/conformer/:conformerId"
        element={<WorkspacePage />}
      />
      <Route
        path="/project/:projectId/molecule/:moleculeId/conformer/:conformerId/wizard"
        element={<WizardPage />}
      />
    </Routes>
  );
}
