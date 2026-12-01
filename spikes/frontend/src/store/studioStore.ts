import { create } from "zustand";
import type {
  CanvasLayer,
  CursorRoleItem,
  Hotspot,
  MotionParams,
  PreviewBackground,
  StudioSection,
  ThemeMode,
} from "../types/studio";

interface RoleSnapshot {
  roles: CursorRoleItem[];
}

interface StudioState {
  activeSection: StudioSection;
  theme: ThemeMode;
  previewBg: PreviewBackground;

  // Canvas settings
  zoom: number;
  panX: number;
  panY: number;
  showGrid: boolean;
  showSafeArea: boolean;
  showHotspot: boolean;
  showMaskOverlay: boolean;
  editingHotspot: boolean;

  // Roles & Selection
  roles: CursorRoleItem[];
  selectedRoleId: string;
  selectedLayerId: string | null;

  // Undo / Redo
  past: RoleSnapshot[];
  future: RoleSnapshot[];

  // Animation Studio (continuous time + 12-frame default preview)
  isPlaying: boolean;
  loop: boolean;
  onionSkin: boolean;
  durationMs: number; // default 1200ms (12 frames * 100ms)
  currentTimeMs: number;
  playbackSource: "fixture_sequence" | "live_draft";
  motionParams: MotionParams;

  // Actions
  setActiveSection: (s: StudioSection) => void;
  toggleTheme: () => void;
  setPreviewBg: (bg: PreviewBackground) => void;
  setZoom: (z: number) => void;
  setPan: (x: number, y: number) => void;
  toggleOverlay: (key: "showGrid" | "showSafeArea" | "showHotspot" | "showMaskOverlay" | "editingHotspot") => void;

  selectRole: (roleId: string) => void;
  selectLayer: (layerId: string | null) => void;

  updateLayer: (roleId: string, layerId: string, patch: Partial<CanvasLayer>, recordHistory?: boolean) => void;
  moveLayerOrder: (roleId: string, layerId: string, direction: "up" | "down") => void;
  addImportedLayer: (roleId: string, name: string, src: string) => void;
  setHotspot: (roleId: string, hotspot: Hotspot) => void;

  toggleRoleApprove: (roleId: string) => void;
  toggleRoleLock: (roleId: string) => void;

  undo: () => void;
  redo: () => void;

  // Animation actions
  setIsPlaying: (playing: boolean) => void;
  setCurrentTimeMs: (ms: number) => void;
  stepFrame: (delta: number) => void;
  toggleAnimationFlag: (key: "loop" | "onionSkin") => void;
  setPlaybackSource: (src: "fixture_sequence" | "live_draft") => void;
  updateMotionParams: (patch: Partial<MotionParams>) => void;
}

const cloneRoles = (roles: CursorRoleItem[]): CursorRoleItem[] =>
  roles.map((r) => ({
    ...r,
    hotspot: { ...r.hotspot },
    status: { ...r.status },
    layers: r.layers.map((l) => ({ ...l })),
  }));

const INITIAL_ROLES: CursorRoleItem[] = [
  {
    id: "pointer",
    labelVi: "Mũi tên chính",
    geometryHint: "Mũi tên NW, hotspot đầu nhọn",
    hotspot: { x: 6, y: 4 },
    dataSource: "fixture_png",
    status: {
      approval: "approved",
      lock: "locked",
      lockReason: "Đã duyệt chuẩn silhouette",
      job: "idle",
      qc: "passed",
      revision: 3,
      isDirty: false,
      exported: true,
    },
    layers: [
      {
        id: "layer-pointer-func",
        name: "Arrow Core (Functional)",
        semanticTag: "functional",
        src: "/fixtures/pointer-48.png",
        x: 0,
        y: 0,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 1,
        visible: true,
        locked: true,
      },
      {
        id: "layer-pointer-motif",
        name: "Crystal Spark (Motif)",
        semanticTag: "decorative",
        src: "/fixtures/motif-spark-48.png",
        x: 10,
        y: 8,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 0.9,
        visible: true,
        locked: false,
      },
    ],
  },
  {
    id: "working",
    labelVi: "Đang xử lý nền",
    geometryHint: "Mũi tên NW tĩnh + hiệu ứng động",
    hotspot: { x: 6, y: 4 },
    dataSource: "fixture_png",
    status: {
      approval: "needs_review",
      lock: "unlocked",
      job: "running",
      qc: "stale",
      revision: 2,
      isDirty: true,
      exported: false,
    },
    layers: [
      {
        id: "layer-working-func",
        name: "Arrow Core (Static Functional)",
        semanticTag: "functional",
        src: "/fixtures/pointer-48.png",
        x: 0,
        y: 0,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 1,
        visible: true,
        locked: true,
      },
      {
        id: "layer-working-motif",
        name: "Orbit Ring (Animated)",
        semanticTag: "decorative",
        src: "/fixtures/motif-spark-48.png",
        x: 12,
        y: 12,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 1,
        visible: true,
        locked: false,
      },
    ],
  },
  {
    id: "busy",
    labelVi: "Đang bận",
    geometryHint: "Biểu tượng tải 12 frame, hotspot tâm",
    hotspot: { x: 24, y: 24 },
    dataSource: "fixture_png",
    status: {
      approval: "needs_review",
      lock: "unlocked",
      job: "idle",
      qc: "warning",
      revision: 2,
      isDirty: false,
      exported: false,
    },
    layers: [
      {
        id: "layer-busy-core",
        name: "Busy Core (Static Functional)",
        semanticTag: "functional",
        src: "/fixtures/busy-core-48.png",
        x: 0,
        y: 0,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 1,
        visible: true,
        locked: true,
      },
      {
        id: "layer-busy-orbit",
        name: "Orbit Sparks (Animated)",
        semanticTag: "decorative",
        src: "/fixtures/motif-spark-48.png",
        x: 13,
        y: 0,
        scaleX: 0.7,
        scaleY: 0.7,
        rotation: 0,
        opacity: 1,
        visible: true,
        locked: false,
      },
    ],
  },
  {
    id: "precision",
    labelVi: "Chọn chính xác",
    geometryHint: "Crosshair rõ ràng, tâm trong suốt hợp lệ",
    hotspot: { x: 24, y: 24 },
    dataSource: "fixture_png",
    status: {
      approval: "unreviewed",
      lock: "unlocked",
      job: "idle",
      qc: "passed",
      revision: 1,
      isDirty: false,
      exported: false,
    },
    layers: [
      {
        id: "layer-prec-func",
        name: "Crosshair (Functional)",
        semanticTag: "functional",
        src: "/fixtures/precision-48.png",
        x: 0,
        y: 0,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 1,
        visible: true,
        locked: false,
      },
    ],
  },
  ...[
    ["help", "Trợ giúp", "Mũi tên NW + ?", 6, 4],
    ["text", "Chọn văn bản", "I-beam, hotspot tâm", 24, 24],
    ["handwriting", "Viết tay", "Ngòi bút, đầu bút", 8, 40],
    ["unavailable", "Không khả dụng", "Vòng tròn gạch chéo", 24, 24],
    ["resize_vertical", "Đổi cỡ dọc", "Mũi tên 2 đầu dọc", 24, 24],
    ["resize_horizontal", "Đổi cỡ ngang", "Mũi tên 2 đầu ngang", 24, 24],
    ["resize_diagonal_nwse", "Đổi cỡ chéo NW-SE", "Mũi tên chéo ↖↘", 24, 24],
    ["resize_diagonal_nesw", "Đổi cỡ chéo NE-SW", "Mũi tên chéo ↗↙", 24, 24],
    ["move", "Di chuyển", "Mũi tên 4 hướng", 24, 24],
    ["alternate", "Chọn thay thế", "Mũi tên hướng lên", 24, 6],
    ["link", "Liên kết", "Bàn tay chỉ, đầu ngón trỏ", 18, 6],
    ["location", "Vị trí", "Pin vị trí", 24, 38],
    ["person", "Người dùng", "Điểm chọn người", 24, 24],
  ].map(([id, labelVi, geometryHint, hx, hy]) => ({
    id: id as string,
    labelVi: labelVi as string,
    geometryHint: geometryHint as string,
    hotspot: { x: hx as number, y: hy as number },
    dataSource: "fixture_png" as const,
    status: {
      approval: "unreviewed" as const,
      lock: "unlocked" as const,
      job: "idle" as const,
      qc: "not_run" as const,
      revision: 1,
      isDirty: false,
      exported: false,
    },
    layers: [
      {
        id: `layer-${id}-base`,
        name: `${id} Fixture`,
        semanticTag: "functional" as const,
        src: "/fixtures/pointer-48.png",
        x: 0,
        y: 0,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 0.75,
        visible: true,
        locked: false,
      },
    ],
  })),
];

export const useStudioStore = create<StudioState>((set, get) => ({
  activeSection: "roles",
  theme: "dark",
  previewBg: "checker",

  zoom: 8,
  panX: 0,
  panY: 0,
  showGrid: true,
  showSafeArea: true,
  showHotspot: true,
  showMaskOverlay: false,
  editingHotspot: false,

  roles: INITIAL_ROLES,
  selectedRoleId: "pointer",
  selectedLayerId: "layer-pointer-motif",

  past: [],
  future: [],

  isPlaying: true,
  loop: true,
  onionSkin: false,
  durationMs: 1200,
  currentTimeMs: 0,
  playbackSource: "fixture_sequence",
  motionParams: {
    preset: "orbit",
    amplitudePx: 13,
    speedMultiplier: 1,
    phaseOffsetDeg: 0,
  },

  setActiveSection: (activeSection) => set({ activeSection }),
  toggleTheme: () =>
    set((s) => {
      const next = s.theme === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      return { theme: next };
    }),
  setPreviewBg: (previewBg) => set({ previewBg }),
  setZoom: (zoom) => set({ zoom: Math.max(1, Math.min(16, Math.round(zoom))) }),
  setPan: (panX, panY) => set({ panX, panY }),
  toggleOverlay: (key) => set((s) => ({ [key]: !s[key] })),

  selectRole: (roleId) =>
    set((s) => {
      const role = s.roles.find((r) => r.id === roleId);
      const firstLayer = role?.layers[role.layers.length - 1]?.id ?? null;
      return { selectedRoleId: roleId, selectedLayerId: firstLayer };
    }),
  selectLayer: (selectedLayerId) => set({ selectedLayerId }),

  updateLayer: (roleId, layerId, patch, recordHistory = true) =>
    set((s) => {
      const role = s.roles.find((r) => r.id === roleId);
      if (!role || role.status.lock === "locked") return s;

      const past = recordHistory ? [...s.past.slice(-24), { roles: cloneRoles(s.roles) }] : s.past;
      const roles = s.roles.map((r) => {
        if (r.id !== roleId) return r;
        return {
          ...r,
          status: {
            ...r.status,
            isDirty: true,
            qc: r.status.qc === "passed" ? ("stale" as const) : r.status.qc,
          },
          layers: r.layers.map((l) => (l.id === layerId ? { ...l, ...patch } : l)),
        };
      });
      return { roles, past, future: recordHistory ? [] : s.future };
    }),

  moveLayerOrder: (roleId, layerId, direction) =>
    set((s) => {
      const role = s.roles.find((r) => r.id === roleId);
      if (!role || role.status.lock === "locked") return s;
      const idx = role.layers.findIndex((l) => l.id === layerId);
      if (idx === -1) return s;
      const targetIdx = direction === "up" ? idx + 1 : idx - 1;
      if (targetIdx < 0 || targetIdx >= role.layers.length) return s;

      const past = [...s.past.slice(-24), { roles: cloneRoles(s.roles) }];
      const nextLayers = [...role.layers];
      const [item] = nextLayers.splice(idx, 1);
      if (item) nextLayers.splice(targetIdx, 0, item);

      return {
        past,
        future: [],
        roles: s.roles.map((r) =>
          r.id === roleId
            ? {
                ...r,
                layers: nextLayers,
                status: { ...r.status, isDirty: true, qc: "stale" },
              }
            : r
        ),
      };
    }),

  addImportedLayer: (roleId, name, src) =>
    set((s) => {
      const role = s.roles.find((r) => r.id === roleId);
      if (!role || role.status.lock === "locked") return s;
      const past = [...s.past.slice(-24), { roles: cloneRoles(s.roles) }];
      const newLayer: CanvasLayer = {
        id: `layer-import-${Date.now()}`,
        name,
        semanticTag: "decorative",
        src,
        x: 0,
        y: 0,
        scaleX: 1,
        scaleY: 1,
        rotation: 0,
        opacity: 1,
        visible: true,
        locked: false,
      };
      return {
        past,
        future: [],
        selectedLayerId: newLayer.id,
        roles: s.roles.map((r) =>
          r.id === roleId
            ? {
                ...r,
                dataSource: "user_import",
                layers: [...r.layers, newLayer],
                status: { ...r.status, isDirty: true, qc: "stale" },
              }
            : r
        ),
      };
    }),

  setHotspot: (roleId, hotspot) =>
    set((s) => {
      const role = s.roles.find((r) => r.id === roleId);
      if (!role || role.status.lock === "locked") return s;
      const clamped: Hotspot = {
        x: Math.max(0, Math.min(47, Math.round(hotspot.x))),
        y: Math.max(0, Math.min(47, Math.round(hotspot.y))),
      };
      const past = [...s.past.slice(-24), { roles: cloneRoles(s.roles) }];
      return {
        past,
        future: [],
        roles: s.roles.map((r) =>
          r.id === roleId
            ? {
                ...r,
                hotspot: clamped,
                status: { ...r.status, isDirty: true, qc: "stale" },
              }
            : r
        ),
      };
    }),

  toggleRoleApprove: (roleId) =>
    set((s) => ({
      roles: s.roles.map((r) =>
        r.id === roleId
          ? {
              ...r,
              status: {
                ...r.status,
                approval: r.status.approval === "approved" ? "needs_review" : "approved",
              },
            }
          : r
      ),
    })),

  toggleRoleLock: (roleId) =>
    set((s) => ({
      roles: s.roles.map((r) =>
        r.id === roleId
          ? {
              ...r,
              status: {
                ...r.status,
                lock: r.status.lock === "locked" ? "unlocked" : "locked",
                lockReason: r.status.lock === "locked" ? undefined : "Khóa thủ công bởi designer",
              },
            }
          : r
      ),
    })),

  undo: () => {
    const { past, future, roles } = get();
    const prev = past[past.length - 1];
    if (!prev) return;
    set({
      roles: prev.roles,
      past: past.slice(0, -1),
      future: [{ roles: cloneRoles(roles) }, ...future],
    });
  },

  redo: () => {
    const { past, future, roles } = get();
    const next = future[0];
    if (!next) return;
    set({
      roles: next.roles,
      past: [...past, { roles: cloneRoles(roles) }],
      future: future.slice(1),
    });
  },

  setIsPlaying: (isPlaying) => set({ isPlaying }),
  setCurrentTimeMs: (ms) => {
    const { durationMs, loop } = get();
    let wrapped = ms;
    if (loop) {
      wrapped = ((ms % durationMs) + durationMs) % durationMs;
    } else {
      wrapped = Math.max(0, Math.min(durationMs - 1, ms));
    }
    set({ currentTimeMs: wrapped });
  },
  stepFrame: (delta) => {
    const { currentTimeMs, durationMs } = get();
    const frameDuration = durationMs / 12;
    const currentIdx = Math.floor(currentTimeMs / frameDuration);
    const nextIdx = ((currentIdx + delta) % 12 + 12) % 12;
    set({ isPlaying: false, currentTimeMs: nextIdx * frameDuration });
  },
  toggleAnimationFlag: (key) => set((s) => ({ [key]: !s[key] })),
  setPlaybackSource: (playbackSource) => set({ playbackSource }),
  updateMotionParams: (patch) =>
    set((s) => ({ motionParams: { ...s.motionParams, ...patch } })),
}));
