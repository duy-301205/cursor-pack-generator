import { lazy, Suspense, useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle,
  Export,
  FilmStrip,
  FolderOpen,
  GearSix,
  Lightbulb,
  Moon,
  ShieldCheck,
  SquaresFour,
  Sun,
  Warning,
  X,
} from "@phosphor-icons/react";
import { bootstrapLocalSession, getRuntimeConfig } from "../api/client";
import { useHealth, useProjectSummary, useProjects, useReady } from "../api/hooks";
import { useWorkspaceStore, type WorkspaceSection } from "./store/workspaceStore";
import { ConnectionDialog } from "../components/ConnectionDialog";
import { JobBanner } from "../components/JobBanner";
import { ProjectLibrary } from "../features/projects/ProjectLibrary";

const ConceptStudio = lazy(() =>
  import("../features/concept/ConceptStudio").then((m) => ({ default: m.ConceptStudio }))
);
const RoleStudio = lazy(() =>
  import("../features/roles/RoleStudio").then((m) => ({ default: m.RoleStudio }))
);
const AnimationStudio = lazy(() =>
  import("../features/animation/AnimationStudio").then((m) => ({ default: m.AnimationStudio }))
);
const QCStudio = lazy(() =>
  import("../features/qc/QCStudio").then((m) => ({ default: m.QCStudio }))
);
const ExportCenter = lazy(() =>
  import("../features/export/ExportCenter").then((m) => ({ default: m.ExportCenter }))
);
const SettingsView = lazy(() =>
  import("../features/settings/SettingsView").then((m) => ({ default: m.SettingsView }))
);

const NAV_ITEMS: { id: WorkspaceSection; label: string; icon: typeof SquaresFour }[] = [
  { id: "projects", label: "Dự án", icon: FolderOpen },
  { id: "concept", label: "Ý tưởng", icon: Lightbulb },
  { id: "roles", label: "17 Roles", icon: SquaresFour },
  { id: "animation", label: "Animation", icon: FilmStrip },
  { id: "qc", label: "Kiểm tra QC", icon: ShieldCheck },
  { id: "export", label: "Xuất Pack", icon: Export },
];

export function AppShell() {
  const qc = useQueryClient();
  const [, setBootstrapped] = useState(false);
  const {
    activeSection,
    activeProjectId,
    theme,
    notices,
    setActiveSection,
    setActiveProjectId,
    toggleTheme,
    setConnectionModalOpen,
    dismissNotice,
  } = useWorkspaceStore();

  useEffect(() => {
    if (!getRuntimeConfig().token) {
      bootstrapLocalSession().then((ok) => {
        if (ok) {
          setBootstrapped(true);
          qc.invalidateQueries();
        }
      });
    }
  }, [qc]);

  const health = useHealth();
  const ready = useReady();
  const projectsQuery = useProjects(0, 50);
  const summaryQuery = useProjectSummary(activeProjectId);

  const projects = projectsQuery.data?.items ?? [];
  const isConnected = Boolean(health.data && ready.data?.ready);

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden" style={{ background: "var(--surface-base)" }}>
      {/* Top Bar */}
      <header
        className="h-11 px-3 border-b flex items-center justify-between gap-3 shrink-0"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="font-semibold text-sm tracking-tight shrink-0">Cursor Pack Generator</span>

          {/* Project Switcher */}
          <select
            aria-label="Chọn project đang làm việc"
            value={activeProjectId ?? ""}
            onChange={(e) => setActiveProjectId(e.target.value || null)}
            className="h-7 px-2 rounded border text-xs max-w-[220px]"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            <option value="">-- Chọn Project --</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.complete_roles}/17)
              </option>
            ))}
          </select>

          {summaryQuery.data && (
            <div className="hidden md:flex items-center gap-2 text-[11px] font-mono-tech" style={{ color: "var(--text-secondary)" }}>
              <span>Roles: {summaryQuery.data.complete_roles}/17</span>
              <span>Approved: {summaryQuery.data.approved_roles}/17</span>
              <span>ANI: {summaryQuery.data.complete_animations}/3</span>
            </div>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          {/* Connection Status */}
          <button
            type="button"
            onClick={() => setConnectionModalOpen(true)}
            className="h-7 px-2.5 inline-flex items-center gap-1.5 rounded border text-xs cursor-pointer"
            style={{
              background: "var(--surface-elevated)",
              borderColor: isConnected ? "var(--status-approved)" : "var(--status-locked)",
              color: isConnected ? "var(--status-approved)" : "var(--status-locked)",
            }}
          >
            {isConnected ? (
              <CheckCircle size={13} aria-hidden="true" />
            ) : (
              <Warning size={13} aria-hidden="true" />
            )}
            <span>{isConnected ? "API v1 Sẵn sàng" : "Kết nối API"}</span>
          </button>

          {activeProjectId && (
            <>
              <button
                type="button"
                onClick={() => setActiveSection("qc")}
                className="h-7 px-2.5 rounded border text-xs cursor-pointer"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
              >
                QC
              </button>
              <button
                type="button"
                onClick={() => setActiveSection("export")}
                className="h-7 px-2.5 inline-flex items-center gap-1 rounded text-xs font-medium cursor-pointer"
                style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
              >
                <Export size={13} aria-hidden="true" />
                <span>Xuất Pack</span>
              </button>
            </>
          )}

          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Chuyển sang Light Theme" : "Chuyển sang Dark Theme"}
            title="Đổi Dark / Light Theme"
            className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            {theme === "dark" ? <Sun size={14} aria-hidden="true" /> : <Moon size={14} aria-hidden="true" />}
          </button>
        </div>
      </header>

      {/* Active Job Polling Banner */}
      <JobBanner />

      {/* Main Workspace */}
      <div className="flex flex-1 min-h-0">
        <nav
          aria-label="Điều hướng Studio"
          className="w-16 border-r flex flex-col items-center justify-between py-2 shrink-0"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <div className="flex flex-col items-center gap-1.5">
            {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
              const active = activeSection === id;
              return (
                <button
                  key={id}
                  type="button"
                  aria-current={active ? "page" : undefined}
                  onClick={() => setActiveSection(id)}
                  className="w-14 py-1.5 rounded flex flex-col items-center gap-0.5 text-[10px] cursor-pointer"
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
          </div>

          <button
            type="button"
            aria-current={activeSection === "settings" ? "page" : undefined}
            onClick={() => setActiveSection("settings")}
            className="w-14 py-1.5 rounded flex flex-col items-center gap-0.5 text-[10px] cursor-pointer"
            style={{
              background: activeSection === "settings" ? "var(--accent-subtle)" : "transparent",
              color: activeSection === "settings" ? "var(--focus-ring)" : "var(--text-secondary)",
            }}
          >
            <GearSix size={18} aria-hidden="true" />
            <span>Cài đặt</span>
          </button>
        </nav>

        <main className="flex-1 min-w-0 min-h-0">
          <Suspense
            fallback={
              <div className="h-full flex items-center justify-center text-xs" style={{ color: "var(--text-secondary)" }}>
                Đang tải workspace...
              </div>
            }
          >
            {activeSection === "projects" && <ProjectLibrary />}
            {activeSection === "concept" && <ConceptStudio />}
            {activeSection === "roles" && <RoleStudio />}
            {activeSection === "animation" && <AnimationStudio />}
            {activeSection === "qc" && <QCStudio />}
            {activeSection === "export" && <ExportCenter />}
            {activeSection === "settings" && <SettingsView />}
          </Suspense>
        </main>
      </div>

      {/* Notices */}
      {notices.length > 0 && (
        <div className="fixed bottom-3 right-3 z-50 flex flex-col gap-1.5 max-w-sm" role="status" aria-live="polite">
          {notices.map((n) => (
            <div
              key={n.id}
              className="px-3 py-2 rounded border text-xs flex items-center justify-between gap-2 shadow-lg"
              style={{
                background:
                  n.kind === "error"
                    ? "var(--status-error-bg)"
                    : n.kind === "success"
                      ? "var(--status-approved-bg)"
                      : "var(--surface-elevated)",
                borderColor:
                  n.kind === "error"
                    ? "var(--status-error)"
                    : n.kind === "success"
                      ? "var(--status-approved)"
                      : "var(--border-strong)",
                color: "var(--text-primary)",
              }}
            >
              <span>{n.message}</span>
              <button
                type="button"
                aria-label="Đóng thông báo"
                onClick={() => dismissNotice(n.id)}
                className="cursor-pointer shrink-0"
              >
                <X size={13} aria-hidden="true" />
              </button>
            </div>
          ))}
        </div>
      )}

      <ConnectionDialog />
    </div>
  );
}
