import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { useMemo } from "react";
import { Atoms, Bonds, DatasetMesh } from "./Viewer";

interface Atom {
  element: string;
  x: number;
  y: number;
  z: number;
}

interface Bond {
  i: number;
  j: number;
}

interface OverlayViewerProps {
  leftDatasetId: string | null;
  rightDatasetId: string | null;
  leftIso: number;
  rightIso: number;
  leftSignMode: "pos" | "neg" | "both";
  rightSignMode: "pos" | "neg" | "both";
  leftOpacity: number;
  rightOpacity: number;
  showAtoms: boolean;
  showBonds: boolean;
  atoms: Atom[];
  bonds: Bond[];
  grid?: {
    origin: number[];
    axis_vectors: number[][];
    dims: number[];
  } | null;
}

export function OverlayViewer(props: OverlayViewerProps) {
  const scale = useMemo(() => {
    if (!props.grid || !props.atoms.length) return 1;
    const xs = props.atoms.map((a) => a.x);
    const ys = props.atoms.map((a) => a.y);
    const zs = props.atoms.map((a) => a.z);
    const atomExtent = Math.max(
      Math.max(...xs) - Math.min(...xs),
      Math.max(...ys) - Math.min(...ys),
      Math.max(...zs) - Math.min(...zs)
    );
    if (!Number.isFinite(atomExtent) || atomExtent === 0) return 1;
    const axis = props.grid.axis_vectors ?? [];
    const dims = props.grid.dims ?? [];
    if (axis.length !== 3 || dims.length !== 3) return 1;
    const axisLengths = axis.map((vec, idx) => {
      const [vx, vy, vz] = vec;
      const step = Math.sqrt(vx * vx + vy * vy + vz * vz);
      return step * Math.abs(dims[idx] ?? 0);
    });
    const gridExtent = Math.max(...axisLengths);
    if (!Number.isFinite(gridExtent) || gridExtent === 0) return 1;
    const ratio = gridExtent / atomExtent;
    if (ratio > 1.5 && ratio < 2.2) return ratio;
    if (ratio > 0.45 && ratio < 0.7) return ratio;
    return 1;
  }, [props.atoms, props.grid]);
  const atoms = useMemo(
    () =>
      props.atoms.map((atom) => ({
        ...atom,
        x: atom.x * scale,
        y: atom.y * scale,
        z: atom.z * scale,
      })),
    [props.atoms, scale]
  );
  const center = useMemo(() => {
    if (!atoms.length) return [0, 0, 0];
    const xs = atoms.map((a) => a.x);
    const ys = atoms.map((a) => a.y);
    const zs = atoms.map((a) => a.z);
    return [
      (Math.min(...xs) + Math.max(...xs)) / 2,
      (Math.min(...ys) + Math.max(...ys)) / 2,
      (Math.min(...zs) + Math.max(...zs)) / 2,
    ];
  }, [atoms]);

  return (
    <Canvas camera={{ position: [0, 0, 10], fov: 45 }}>
      <ambientLight intensity={0.6} />
      <directionalLight position={[5, 5, 5]} intensity={0.9} />
      <group position={[-center[0], -center[1], -center[2]] as [number, number, number]}>
        <Atoms atoms={atoms} showAtoms={props.showAtoms} />
        <Bonds atoms={atoms} bonds={props.bonds} showBonds={props.showBonds} />
        <DatasetMesh
          datasetId={props.leftDatasetId}
          isoValue={props.leftIso}
          signMode={props.leftSignMode}
          opacity={props.leftOpacity}
          meshColor="#1b4965"
          showAtoms={false}
          showBonds={false}
          atoms={atoms}
          bonds={props.bonds}
          grid={props.grid}
        />
        <DatasetMesh
          datasetId={props.rightDatasetId}
          isoValue={props.rightIso}
          signMode={props.rightSignMode}
          opacity={props.rightOpacity}
          meshColor="#b02e0c"
          showAtoms={false}
          showBonds={false}
          atoms={atoms}
          bonds={props.bonds}
          grid={props.grid}
        />
      </group>
      <OrbitControls />
    </Canvas>
  );
}
