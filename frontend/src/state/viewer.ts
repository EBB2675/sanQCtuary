import { create } from "zustand";

export type SignMode = "pos" | "neg" | "both";
export type CompareMode = "side_by_side" | "overlay";

interface ViewerState {
  selectedDatasetId: string | null;
  isoValue: number;
  signMode: SignMode;
  opacity: number;
  showAtoms: boolean;
  showBonds: boolean;
  compareMode: CompareMode;
  compareLeftId: string | null;
  compareRightId: string | null;
  compareLeftIso: number;
  compareRightIso: number;
  compareLeftOpacity: number;
  compareRightOpacity: number;
  compareLeftSignMode: SignMode;
  compareRightSignMode: SignMode;
  setSelectedDatasetId: (id: string | null) => void;
  setIsoValue: (value: number) => void;
  setSignMode: (mode: SignMode) => void;
  setOpacity: (value: number) => void;
  toggleAtoms: () => void;
  toggleBonds: () => void;
  setCompareMode: (mode: CompareMode) => void;
  setCompareLeftId: (id: string | null) => void;
  setCompareRightId: (id: string | null) => void;
  setCompareLeftIso: (value: number) => void;
  setCompareRightIso: (value: number) => void;
  setCompareLeftOpacity: (value: number) => void;
  setCompareRightOpacity: (value: number) => void;
  setCompareLeftSignMode: (mode: SignMode) => void;
  setCompareRightSignMode: (mode: SignMode) => void;
}

export const useViewerStore = create<ViewerState>((set) => ({
  selectedDatasetId: null,
  isoValue: 0.02,
  signMode: "both",
  opacity: 0.7,
  showAtoms: true,
  showBonds: true,
  compareMode: "side_by_side",
  compareLeftId: null,
  compareRightId: null,
  compareLeftIso: 0.02,
  compareRightIso: 0.02,
  compareLeftOpacity: 0.7,
  compareRightOpacity: 0.7,
  compareLeftSignMode: "both",
  compareRightSignMode: "both",
  setSelectedDatasetId: (id) => set({ selectedDatasetId: id }),
  setIsoValue: (value) => set({ isoValue: value }),
  setSignMode: (mode) => set({ signMode: mode }),
  setOpacity: (value) => set({ opacity: value }),
  toggleAtoms: () => set((state) => ({ showAtoms: !state.showAtoms })),
  toggleBonds: () => set((state) => ({ showBonds: !state.showBonds })),
  setCompareMode: (mode) => set({ compareMode: mode }),
  setCompareLeftId: (id) => set({ compareLeftId: id }),
  setCompareRightId: (id) => set({ compareRightId: id }),
  setCompareLeftIso: (value) => set({ compareLeftIso: value }),
  setCompareRightIso: (value) => set({ compareRightIso: value }),
  setCompareLeftOpacity: (value) => set({ compareLeftOpacity: value }),
  setCompareRightOpacity: (value) => set({ compareRightOpacity: value }),
  setCompareLeftSignMode: (mode) => set({ compareLeftSignMode: mode }),
  setCompareRightSignMode: (mode) => set({ compareRightSignMode: mode }),
}));
