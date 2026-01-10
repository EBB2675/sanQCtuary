import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { useEffect, useMemo, useState } from "react";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Group } from "three";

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

export interface ViewerProps {
  datasetId: string | null;
  isoValue: number;
  signMode: "pos" | "neg" | "both";
  opacity: number;
  meshColor?: string;
  showAtoms: boolean;
  showBonds: boolean;
  atoms: Atom[];
  bonds: Bond[];
}

const ELEMENT_COLORS: Record<string, string> = {
  H: "#f4f1e9",
  C: "#222222",
  N: "#2b59c3",
  O: "#d62828",
  F: "#2a9d8f",
  P: "#f4a261",
  S: "#f6bd60",
  Cl: "#5f9ea0",
  Br: "#8d6a9f",
  I: "#6d597a",
};

export function DatasetMesh({ datasetId, isoValue, signMode, opacity, meshColor }: ViewerProps) {
  const [mesh, setMesh] = useState<Group | null>(null);

  useEffect(() => {
    if (!datasetId) {
      setMesh(null);
      return;
    }
    let canceled = false;
    const controller = new AbortController();
    fetch(`/api/datasets/${datasetId}/mesh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ iso_value: isoValue, sign_mode: signMode }),
      signal: controller.signal,
    })
      .then((res) => res.blob())
      .then((blob) => {
        if (canceled) return;
        const url = URL.createObjectURL(blob);
        const loader = new GLTFLoader();
        loader.load(
          url,
          (gltf) => {
            if (canceled) return;
            gltf.scene.traverse((child) => {
              if ("material" in child && child.material) {
                const material = child.material as any;
                material.transparent = true;
                material.opacity = opacity;
                if (meshColor) {
                  material.color?.set(meshColor);
                }
              }
            });
            setMesh(gltf.scene);
            URL.revokeObjectURL(url);
          },
          undefined,
          () => {
            URL.revokeObjectURL(url);
          }
        );
      })
      .catch(() => {
        if (!canceled) {
          setMesh(null);
        }
      });
    return () => {
      canceled = true;
      controller.abort();
    };
  }, [datasetId, isoValue, signMode, opacity]);

  if (!mesh) return null;
  return <primitive object={mesh} />;
}

export function Atoms({ atoms, showAtoms }: { atoms: Atom[]; showAtoms: boolean }) {
  if (!showAtoms) return null;
  return (
    <group>
      {atoms.map((atom, idx) => (
        <mesh key={idx} position={[atom.x, atom.y, atom.z]}>
          <sphereGeometry args={[0.3, 32, 32]} />
          <meshStandardMaterial color={ELEMENT_COLORS[atom.element] || "#777"} />
        </mesh>
      ))}
    </group>
  );
}

export function Bonds({ atoms, bonds, showBonds }: { atoms: Atom[]; bonds: Bond[]; showBonds: boolean }) {
  if (!showBonds) return null;
  return (
    <group>
      {bonds.map((bond, idx) => {
        const start = atoms[bond.i];
        const end = atoms[bond.j];
        if (!start || !end) return null;
        const mid = [(start.x + end.x) / 2, (start.y + end.y) / 2, (start.z + end.z) / 2];
        const dx = end.x - start.x;
        const dy = end.y - start.y;
        const dz = end.z - start.z;
        const length = Math.sqrt(dx * dx + dy * dy + dz * dz);
        const angle = Math.acos(dz / length);
        const axis = [-dy, dx, 0];
        return (
          <mesh key={idx} position={mid as [number, number, number]} rotation={[angle, 0, Math.atan2(axis[1], axis[0])]}>
            <cylinderGeometry args={[0.08, 0.08, length, 16]} />
            <meshStandardMaterial color="#555" />
          </mesh>
        );
      })}
    </group>
  );
}

export function ViewerScene(props: ViewerProps) {
  const { atoms, bonds } = props;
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
    <group position={[-center[0], -center[1], -center[2]] as [number, number, number]}>
      <Atoms atoms={atoms} showAtoms={props.showAtoms} />
      <Bonds atoms={atoms} bonds={bonds} showBonds={props.showBonds} />
      <DatasetMesh {...props} atoms={atoms} bonds={bonds} />
    </group>
  );
}

export function Viewer(props: ViewerProps) {
  return (
    <Canvas camera={{ position: [0, 0, 10], fov: 45 }}>
      <ambientLight intensity={0.6} />
      <directionalLight position={[5, 5, 5]} intensity={0.9} />
      <ViewerScene {...props} />
      <OrbitControls />
    </Canvas>
  );
}
