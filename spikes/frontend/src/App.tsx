import { useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { Panel, PanelGroup, PanelResizeHandle } from "react-resizable-panels";
import {
  ArrowClockwise,
  ArrowCounterClockwise,
  CheckCircle,
  Export,
  FilmStrip,
  FolderOpen,
  Lightbulb,
  Lock,
  LockOpen,
  Moon,
  ShieldCheck,
  Sparkle,
  SquaresFour,
  Sun,
  X,
} from "@phosphor-icons/react";
import { useStudioStore } from "./store/studioStore";
import { RoleListPanel } from "./components/RoleListPanel";
import { CanvasEditor } from "./components/CanvasEditor";
import { ActualSizePreview } from "./components/ActualSizePreview";
import { RoleInspectorPanel } from "./components/RoleInspectorPanel";
import { AnimationStudioSpike } from "./components/AnimationStudioSpike";
import { StatusBadges } from "./components/StatusBadges";
import type { StudioSection } from "./types/studio";

const NAV_ITEMS: { id: StudioSection; label: string; icon: typeof SquaresFour }[] = [
  { id: "projects", label: "Dự án", icon: FolderOpen },
  { id: "concept", label: "Ý tưởng", icon: Lightbulb },
  { id: "roles", label: "17 Roles", icon: SquaresFour },
  { id: "animation", label: "Animation", icon: FilmStrip },
  { id: "qc", label: "Kiểm tra QC", icon: ShieldCheck },
  { id: "export", label: "Xuất Pack", icon: Export },
];

export function App() {
  const {
    activeSection,
    theme,
    roles,
    selectedRoleId,
    selectedLayerId,
    past,
    future,
    zoom,
    setActiveSection,
    toggleTheme,
    setZoom,
    undo,
    redo,
    updateLayer,
    toggleRoleApprove,
    toggleRoleLock,
  } = useStudioStore();

  const [generateDialogOpen, setGenerateDialogOpen] = useState(false);

  const selectedRole = roles.find((r) => r.id === selectedRoleId) ?? roles[0];
  const unlockedCount = roles.filter((r) => r.status.lock === "unlocked").length;
  const lockedCount = roles.length - unlockedCount;

  // Global keyboard shortcuts with input guard
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target?.isContentEditable) {
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !e.shiftKey) {
        e.preventDefault();
        undo();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === "y" || (e.shiftKey && e.key.toLowerCase() === "z"))) {
        e.preventDefault();
        redo();
        return;
      }

      if (activeSection === "roles") {
        if (e.key === "[") {
          e.preventDefault();
          setZoom(zoom - 2);
        } else if (e.key === "]") {
          e.preventDefault();
          setZoom(zoom + 2);
        } else if (
          ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key) &&
          selectedRole &&
          selectedLayerId &&
          selectedRole.status.lock !== "locked"
        ) {
          const layer = selectedRole.layers.find((l) => l.id === selectedLayerId);
          if (layer && !layer.locked) {
            e.preventDefault();
            const step = e.shiftKey ? 4 : 1;
            const dx = e.key === "ArrowLeft" ? -step : e.key === "ArrowRight" ? step : 0;
            const dy = e.key === "ArrowUp" ? -step : e.key === "ArrowDown" ? step : 0;
            updateLayer(selectedRole.id, layer.id, { x: layer.x + dx, y: layer.y + dy });
          }
        }
      }

      if (activeSection === "animation" && e.code === "Space") {
        e.preventDefault();
        const st = useStudioStore.getState();
        st.setIsPlaying(!st.isPlaying);
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeSection, zoom, selectedRole, selectedLayerId, undo, redo, setZoom, updateLayer]);

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden" style={{ background: "var(--surface-base)" }}>
      {/* Top Bar */}
      <header
        className="h-11 px-3 border-b flex items-center justify-between gap-3 shrink-0"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center gap-3 min-w-0">
          <span className="font-semibold text-sm tracking-tight">Cursor Pack Generator</span>
          <span
            className="text-[11px] font-mono-tech px-1.5 py-0.5 rounded border"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}
          >
            SPIKE · midnight-smoke
          </span>
          {selectedRole && <StatusBadges status={selectedRole.status} />}
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={past.length === 0}
            onClick={undo}
            aria-label="Hoàn tác (Ctrl+Z)"
            title="Hoàn tác (Ctrl+Z)"
            className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer disabled:opacity-35"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            <ArrowCounterClockwise size={15} aria-hidden="true" />
          </button>
          <button
            type="button"
            disabled={future.length === 0}
            onClick={redo}
            aria-label="Làm lại (Ctrl+Y)"
            title="Làm lại (Ctrl+Y)"
            className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer disabled:opacity-35"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            <ArrowClockwise size={15} aria-hidden="true" />
          </button>

          {selectedRole && (
            <>
              <button
                type="button"
                aria-pressed={selectedRole.status.approval === "approved"}
                onClick={() => toggleRoleApprove(selectedRole.id)}
                className="h-7 px-2.5 inline-flex items-center gap-1 rounded border text-xs cursor-pointer ml-1"
                style={{
                  borderColor:
                    selectedRole.status.approval === "approved"
                      ? "var(--status-approved)"
                      : "var(--border-subtle)",
                  background:
                    selectedRole.status.approval === "approved"
                      ? "var(--status-approved-bg)"
                      : "var(--surface-elevated)",
                }}
              >
                <CheckCircle size={14} aria-hidden="true" />
                <span>{selectedRole.status.approval === "approved" ? "Đã duyệt" : "Duyệt"}</span>
              </button>

              <button
                type="button"
                aria-pressed={selectedRole.status.lock === "locked"}
                onClick={() => toggleRoleLock(selectedRole.id)}
                className="h-7 px-2.5 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
                style={{
                  borderColor:
                    selectedRole.status.lock === "locked"
                      ? "var(--status-locked)"
                      : "var(--border-subtle)",
                  background:
                    selectedRole.status.lock === "locked"
                      ? "var(--status-locked-bg)"
                      : "var(--surface-elevated)",
                }}
              >
                {selectedRole.status.lock === "locked" ? (
                  <Lock size={14} aria-hidden="true" />
                ) : (
                  <LockOpen size={14} aria-hidden="true" />
                )}
                <span>{selectedRole.status.lock === "locked" ? "Mở khóa" : "Khóa"}</span>
              </button>
            </>
          )}

          {/* Dialog Focus Trap Test Trigger */}
          <Dialog.Root open={generateDialogOpen} onOpenChange={setGenerateDialogOpen}>
            <Dialog.Trigger asChild>
              <button
                type="button"
                className="h-7 px-2.5 inline-flex items-center gap-1 rounded text-xs font-medium cursor-pointer ml-1"
                style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
              >
                <Sparkle size={14} aria-hidden="true" />
                <span>Generate All</span>
              </button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 bg-black/60 z-40" />
              <Dialog.Content
                className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[420px] max-w-[92vw] rounded-lg border p-4 z-50 space-y-3"
                style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
              >
                <div className="flex items-center justify-between">
                  <Dialog.Title className="text-sm font-semibold">
                    Xác nhận phạm vi Generate All
                  </Dialog.Title>
                  <Dialog.Close asChild>
                    <button
                      type="button"
                      aria-label="Đóng hộp thoại"
                      className="h-7 w-7 inline-flex items-center justify-center rounded cursor-pointer"
                    >
                      <X size={15} aria-hidden="true" />
                    </button>
                  </Dialog.Close>
                </div>
                <Dialog.Description className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Thao tác này sẽ chỉ tạo biến thể mới cho <strong>{unlockedCount} role chưa khóa</strong>.
                  Toàn bộ <strong>{lockedCount} role đã khóa</strong> sẽ được giữ nguyên tuyệt đối.
                </Dialog.Description>
                <div className="flex justify-end gap-2 pt-2">
                  <Dialog.Close asChild>
                    <button
                      type="button"
                      className="h-8 px-3 rounded border text-xs cursor-pointer"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    >
                      Hủy
                    </button>
                  </Dialog.Close>
                  <Dialog.Close asChild>
                    <button
                      type="button"
                      className="h-8 px-3 rounded text-xs font-medium cursor-pointer"
                      style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
                    >
                      Xác nhận (Spike Demo)
                    </button>
                  </Dialog.Close>
                </div>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>

          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Chuyển sang Light Theme" : "Chuyển sang Dark Theme"}
            title="Đổi Dark / Light Theme"
            className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer ml-1"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            {theme === "dark" ? <Sun size={15} aria-hidden="true" /> : <Moon size={15} aria-hidden="true" />}
          </button>
        </div>
      </header>

      {/* Main Body: Nav Rail + Studio Content */}
      <div className="flex flex-1 min-h-0">
        {/* Left Navigation Rail */}
        <nav
          aria-label="Điều hướng khu vực studio"
          className="w-16 border-r flex flex-col items-center py-2 gap-1.5 shrink-0"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = activeSection === id;
            return (
              <button
                key={id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => setActiveSection(id)}
                className="w-13 py-1.5 rounded flex flex-col items-center gap-0.5 text-[10px] cursor-pointer"
                style={{
                  background: active ? "var(--accent-subtle)" : "transparent",
                  color: active ? "var(--focus-ring)" : "var(--text-secondary)",
                }}
              >
                <Icon size={18} aria-hidden="true" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>

        {/* Active Studio Content */}
        <main className="flex-1 min-w-0 min-h-0">
          {activeSection === "roles" && (
            <PanelGroup direction="horizontal" className="h-full">
              <Panel defaultSize={20} minSize={15} maxSize={32}>
                <RoleListPanel />
              </Panel>
              <PanelResizeHandle
                className="w-1 transition-colors hover:bg-blue-500/60"
                style={{ background: "var(--border-subtle)" }}
              />
              <Panel defaultSize={54} minSize={35}>
                <div className="flex flex-col h-full">
                  <div className="flex-1 min-h-0">
                    <CanvasEditor />
                  </div>
                  <ActualSizePreview />
                </div>
              </Panel>
              <PanelResizeHandle
                className="w-1 transition-colors hover:bg-blue-500/60"
                style={{ background: "var(--border-subtle)" }}
              />
              <Panel defaultSize={26} minSize={18} maxSize={36}>
                <RoleInspectorPanel />
              </Panel>
            </PanelGroup>
          )}

          {activeSection === "animation" && <AnimationStudioSpike />}

          {activeSection !== "roles" && activeSection !== "animation" && (
            <div className="h-full flex items-center justify-center p-6">
              <div
                className="max-w-md p-5 rounded-lg border space-y-2 text-center"
                style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
              >
                <h2 className="text-sm font-semibold uppercase tracking-wide">
                  Khu vực: {NAV_ITEMS.find((i) => i.id === activeSection)?.label}
                </h2>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Nằm ngoài phạm vi Frontend Technical Spike hiện tại. Khu vực này sẽ được triển khai ở Phase P5 sau khi có Backend API từ Codex.
                </p>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
