import { create } from "zustand";

export type WorkspaceSection =
  | "projects"
  | "concept"
  | "roles"
  | "animation"
  | "qc"
  | "export"
  | "settings";

export type ThemeMode = "dark" | "light";
export type PreviewBackground = "checker" | "light" | "dark";

export interface ToastNotice {
  id: string;
  kind: "error" | "info" | "success";
  message: string;
}

interface WorkspaceState {
  activeSection: WorkspaceSection;
  activeProjectId: string | null;
  selectedRoleId: string;
  selectedRevisionId: string | null;
  selectedAnimationFrame: number;
  previewBg: PreviewBackground;
  zoom: number;
  theme: ThemeMode;
  activeJobId: string | null;
  connectionModalOpen: boolean;
  notices: ToastNotice[];

  setActiveSection: (section: WorkspaceSection) => void;
  setActiveProjectId: (projectId: string | null) => void;
  setSelectedRoleId: (roleId: string) => void;
  setSelectedRevisionId: (revisionId: string | null) => void;
  setSelectedAnimationFrame: (frame: number) => void;
  setPreviewBg: (bg: PreviewBackground) => void;
  setZoom: (zoom: number) => void;
  toggleTheme: () => void;
  setActiveJobId: (jobId: string | null) => void;
  setConnectionModalOpen: (open: boolean) => void;
  pushNotice: (kind: ToastNotice["kind"], message: string) => void;
  dismissNotice: (id: string) => void;
}

export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  activeSection: "projects",
  activeProjectId: null,
  selectedRoleId: "pointer",
  selectedRevisionId: null,
  selectedAnimationFrame: 0,
  previewBg: "checker",
  zoom: 8,
  theme: "dark",
  activeJobId: null,
  connectionModalOpen: false,
  notices: [],

  setActiveSection: (activeSection) => set({ activeSection }),
  setActiveProjectId: (activeProjectId) =>
    set({ activeProjectId, selectedRevisionId: null, activeJobId: null }),
  setSelectedRoleId: (selectedRoleId) =>
    set({ selectedRoleId, selectedRevisionId: null, selectedAnimationFrame: 0 }),
  setSelectedRevisionId: (selectedRevisionId) => set({ selectedRevisionId }),
  setSelectedAnimationFrame: (selectedAnimationFrame) => set({ selectedAnimationFrame }),
  setPreviewBg: (previewBg) => set({ previewBg }),
  setZoom: (zoom) => set({ zoom: Math.max(1, Math.min(16, Math.round(zoom))) }),
  toggleTheme: () =>
    set((s) => {
      const next: ThemeMode = s.theme === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      return { theme: next };
    }),
  setActiveJobId: (activeJobId) => set({ activeJobId }),
  setConnectionModalOpen: (connectionModalOpen) => set({ connectionModalOpen }),
  pushNotice: (kind, message) =>
    set((s) => ({
      notices: [
        ...s.notices.slice(-4),
        { id: `${Date.now()}-${Math.random().toString(36).slice(2)}`, kind, message },
      ],
    })),
  dismissNotice: (id) =>
    set((s) => ({ notices: s.notices.filter((n) => n.id !== id) })),
}));
