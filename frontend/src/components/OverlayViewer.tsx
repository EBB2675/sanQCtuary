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
}

export function OverlayViewer(props: OverlayViewerProps) {
  const center = useMemo(() => {
    if (!props.atoms.length) return [0, 0, 0];
    const xs = props.atoms.map((a) => a.x);
    const ys = props.atoms.map((a) => a.y);
    const zs = props.atoms.map((a) => a.z);
    return [
      (Math.min(...xs) + Math.max(...xs)) / 2,
      (Math.min(...ys) + Math.max(...ys)) / 2,
      (Math.min(...zs) + Math.max(...zs)) / 2,
    ];
  }, [props.atoms]);

  return (
    <Canvas camera={{ position: [0, 0, 10], fov: 45 }}>
      <ambientLight intensity={0.6} />
      <directionalLight position={[5, 5, 5]} intensity={0.9} />
      <group position={[-center[0], -center[1], -center[2]] as [number, number, number]}>
        <Atoms atoms={props.atoms} showAtoms={props.showAtoms} />
        <Bonds atoms={props.atoms} bonds={props.bonds} showBonds={props.showBonds} />
        <DatasetMesh
          datasetId={props.leftDatasetId}
          isoValue={props.leftIso}
          signMode={props.leftSignMode}
          opacity={props.leftOpacity}
          meshColor="#1b4965"
          showAtoms={false}
          showBonds={false}
          atoms={props.atoms}
          bonds={props.bonds}
        />
        <DatasetMesh
          datasetId={props.rightDatasetId}
          isoValue={props.rightIso}
          signMode={props.rightSignMode}
          opacity={props.rightOpacity}
          meshColor="#b02e0c"
          showAtoms={false}
          showBonds={false}
          atoms={props.atoms}
          bonds={props.bonds}
        />
      </group>
      <OrbitControls />
    </Canvas>
  );
}
