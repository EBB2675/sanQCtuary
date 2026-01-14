import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { useEffect, useMemo, useState } from "react";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { AdditiveBlending, DoubleSide, Group, Quaternion, Vector3 } from "three";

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
  grid?: {
    origin: number[];
    axis_vectors: number[][];
    dims: number[];
  } | null;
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

function centerFromAtoms(atoms: Atom[]): [number, number, number] {
  if (!atoms.length) return [0, 0, 0];
  const xs = atoms.map((a) => a.x);
  const ys = atoms.map((a) => a.y);
  const zs = atoms.map((a) => a.z);
  return [
    (Math.min(...xs) + Math.max(...xs)) / 2,
    (Math.min(...ys) + Math.max(...ys)) / 2,
    (Math.min(...zs) + Math.max(...zs)) / 2,
  ];
}

function centerFromGrid(grid?: ViewerProps["grid"] | null): [number, number, number] | null {
  if (!grid) return null;
  const { origin, axis_vectors: axisVectors, dims } = grid;
  if (!origin || !axisVectors || !dims) return null;
  if (axisVectors.length !== 3 || dims.length !== 3 || origin.length !== 3) return null;
  const center = new Vector3(origin[0], origin[1], origin[2]);
  axisVectors.forEach((vec, idx) => {
    const steps = (Math.abs(dims[idx] ?? 0) - 1) / 2;
    center.add(new Vector3(vec[0], vec[1], vec[2]).multiplyScalar(steps));
  });
  return [center.x, center.y, center.z];
}

export function DatasetMesh({ datasetId, isoValue, signMode, opacity, meshColor, atoms, grid }: ViewerProps) {
  const [mesh, setMesh] = useState<Group | null>(null);
  const [negMesh, setNegMesh] = useState<Group | null>(null);
  const meshOffset = useMemo(() => {
    if (!atoms.length) return [0, 0, 0] as [number, number, number];
    const atomCenter = centerFromAtoms(atoms);
    const gridCenter = centerFromGrid(grid);
    if (!gridCenter) return [0, 0, 0] as [number, number, number];
    return [
      atomCenter[0] - gridCenter[0],
      atomCenter[1] - gridCenter[1],
      atomCenter[2] - gridCenter[2],
    ] as [number, number, number];
  }, [atoms, grid]);

  useEffect(() => {
    if (!datasetId) {
      setMesh(null);
      setNegMesh(null);
      return;
    }
    let canceled = false;
    const controller = new AbortController();
    const loadMesh = (sign: "pos" | "neg", color: string, setter: (mesh: Group | null) => void) => {
      const iso = sign === "pos" ? isoValue : -isoValue;
      fetch(`/api/datasets/${datasetId}/mesh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ iso_value: Math.abs(iso), sign_mode: sign }),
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
              gltf.scene.traverse((child: any) => {
                if (!("material" in child) || !child.material) return;
                const materials = Array.isArray(child.material) ? child.material : [child.material];
                materials.forEach((material: any) => {
                  material.transparent = true;
                  material.opacity = opacity;
                  material.vertexColors = false;
                  material.color?.set(color);
                  material.side = DoubleSide;
                  material.depthWrite = false;
                  material.blending = AdditiveBlending;
                });
              });
              gltf.scene.position.add(new Vector3(meshOffset[0], meshOffset[1], meshOffset[2]));
              setter(gltf.scene);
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
            setter(null);
          }
        });
    };
    const effectiveColor = meshColor ?? (signMode === "neg" ? "#e14747" : "#2366ff");
    setMesh(null);
    setNegMesh(null);
    if (signMode === "both") {
      loadMesh("pos", "#2366ff", setMesh);
      loadMesh("neg", "#e14747", setNegMesh);
    } else {
      loadMesh(signMode as "pos" | "neg", effectiveColor, setMesh);
    }
    return () => {
      canceled = true;
      controller.abort();
    };
  }, [datasetId, isoValue, signMode, opacity, meshColor, meshOffset]);

  if (!mesh && !negMesh) return null;
  return (
    <>
      {mesh && <primitive object={mesh} />}
      {negMesh && <primitive object={negMesh} />}
    </>
  );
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
        const dx = end.x - start.x;
        const dy = end.y - start.y;
        const dz = end.z - start.z;
        const length = Math.sqrt(dx * dx + dy * dy + dz * dz);
        if (!Number.isFinite(length) || length === 0) return null;
        const mid = [(start.x + end.x) / 2, (start.y + end.y) / 2, (start.z + end.z) / 2];
        const direction = new Vector3(dx, dy, dz).normalize();
        const quaternion = new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), direction);
        return (
          <mesh key={idx} position={mid as [number, number, number]} quaternion={quaternion}>
            <cylinderGeometry args={[0.08, 0.08, length, 16]} />
            <meshStandardMaterial color="#555" />
          </mesh>
        );
      })}
    </group>
  );
}

function estimateScale(atoms: Atom[], grid?: ViewerProps["grid"] | null) {
  if (!grid || !atoms.length) return 1;
  const xs = atoms.map((a) => a.x);
  const ys = atoms.map((a) => a.y);
  const zs = atoms.map((a) => a.z);
  const atomExtent = Math.max(
    Math.max(...xs) - Math.min(...xs),
    Math.max(...ys) - Math.min(...ys),
    Math.max(...zs) - Math.min(...zs)
  );
  if (!Number.isFinite(atomExtent) || atomExtent === 0) return 1;
  const axis = grid.axis_vectors ?? [];
  const dims = grid.dims ?? [];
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
}

export function ViewerScene(props: ViewerProps) {
  const scale = useMemo(() => estimateScale(props.atoms, props.grid), [props.atoms, props.grid]);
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
  const bonds = props.bonds;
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
    <Canvas style={{ width: "100%", height: "100%" }} camera={{ position: [0, 0, 10], fov: 45 }}>
      <ambientLight intensity={0.6} />
      <directionalLight position={[5, 5, 5]} intensity={0.9} />
      <ViewerScene {...props} />
      <OrbitControls />
    </Canvas>
  );
}
