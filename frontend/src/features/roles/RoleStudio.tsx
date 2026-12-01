import { useEffect, useMemo, useRef, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import * as Tabs from "@radix-ui/react-tabs";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Panel, PanelGroup, PanelResizeHandle } from "react-resizable-panels";
import { Stage, Layer as KonvaLayer, Image as KonvaImage, Rect, Line, Group } from "react-konva";
import type Konva from "konva";
import {
  ArrowCounterClockwise,
  ArrowClockwise,
  CheckCircle,
  Crosshair,
  Eye,
  FloppyDisk,
  GitDiff,
  GridFour,
  HandGrabbing,
  Lock,
  LockOpen,
  MagnifyingGlassMinus,
  MagnifyingGlassPlus,
  Play,
  Selection,
  Sparkle,
  SquareHalf,
  Trash,
  XCircle,
} from "@phosphor-icons/react";
import { apiRequest, formatApiErrorVi, newIdempotencyKey } from "../../api/client";
import { getRolePngArtifactUrl } from "../../api/artifacts";
import { useAuthBlobUrl, useProject, useRoles } from "../../api/hooks";
import type { Schemas } from "../../api/api.generated";
import { ALL_17_ROLES, ROLE_LABELS_VI, type RoleId } from "../../app/locale/vi";
import { useWorkspaceStore } from "../../app/store/workspaceStore";
import { ActualSizePreview } from "../../components/ActualSizePreview";
import { AuthImage } from "../../components/AuthImage";
import { RoleStatusBadges } from "../../components/RoleStatusBadges";

interface SceneNodeItem {
  id: string;
  name: string;
  functional: boolean;
  visible: boolean;
  x: number;
  y: number;
  scale: number;
  rotation: number;
  opacity: number;
}

interface DraftLocalState {
  hotspotX: number;
  hotspotY: number;
  offsetX: number;
  offsetY: number;
  scale: number;
  rotation: number;
  nodes: SceneNodeItem[];
}

function parseSceneToLocal(scene: Record<string, unknown> | null, hotspot: [number, number] | null): DraftLocalState {
  const anchor = (scene?.anchor as [number, number] | undefined) ?? hotspot ?? [6, 4];
  const rawNodes = Array.isArray(scene?.nodes) ? (scene.nodes as Record<string, unknown>[]) : [];
  const nodes: SceneNodeItem[] = rawNodes.map((n, idx) => {
    const layer = (n.layer as Record<string, unknown>) ?? {};
    const tr = (n.transform as Record<string, unknown>) ?? {};
    return {
      id: String(layer.id ?? `node-${idx}`),
      name: String(layer.id ?? `Layer ${idx + 1}`),
      functional: Boolean(layer.functional),
      visible: n.visible !== false,
      x: Number(tr.x ?? 0),
      y: Number(tr.y ?? 0),
      scale: Number(tr.scale ?? 1),
      rotation: Number(tr.rotation ?? 0),
      opacity: Number(n.opacity ?? 1),
    };
  });
  return {
    hotspotX: Math.round(anchor[0] ?? 6),
    hotspotY: Math.round(anchor[1] ?? 4),
    offsetX: 0,
    offsetY: 0,
    scale: Number(Number(scene?.scale ?? 1).toFixed(2)),
    rotation: 0,
    nodes,
  };
}

export function RoleStudio() {
  const qc = useQueryClient();
  const {
    activeProjectId,
    selectedRoleId,
    selectedRevisionId,
    previewBg,
    zoom,
    setSelectedRoleId,
    setSelectedRevisionId,
    setPreviewBg,
    setZoom,
    setActiveJobId,
    pushNotice,
  } = useWorkspaceStore();

  const projectQuery = useProject(activeProjectId);
  const rolesQuery = useRoles(activeProjectId);
  const roles = rolesQuery.data ?? [];
  const roleMap = useMemo(() => new Map(roles.map((r) => [r.role as RoleId, r])), [roles]);
  const selectedRole = roleMap.get(selectedRoleId as RoleId);

  const [selectedForBatch, setSelectedForBatch] = useState<RoleId[]>([]);
  const [confirmGenAllOpen, setConfirmGenAllOpen] = useState(false);

  // Canvas UI overlays
  const [panX, setPanX] = useState(0);
  const [panY, setPanY] = useState(0);
  const [showGrid, setShowGrid] = useState(true);
  const [showSafeArea, setShowSafeArea] = useState(true);
  const [showHotspot, setShowHotspot] = useState(true);
  const [showMask, setShowMask] = useState(false);
  const [editingHotspot, setEditingHotspot] = useState(false);
  const [spacePan, setSpacePan] = useState(false);

  // Revisions & Drafts queries
  const revisionsQuery = useQuery({
    queryKey: ["revisions", activeProjectId, selectedRoleId],
    queryFn: () =>
      apiRequest<{ items?: Array<Record<string, unknown>> } | Array<Record<string, unknown>>>(
        `/api/v1/projects/${activeProjectId}/roles/${selectedRoleId}/revisions`,
        { query: { kind: "role", limit: 30 } }
      ),
    enabled: Boolean(activeProjectId && selectedRoleId),
  });

  const draftsQuery = useQuery({
    queryKey: ["drafts", activeProjectId],
    queryFn: () => apiRequest<Array<Schemas["DraftView"]>>(`/api/v1/projects/${activeProjectId}/drafts`),
    enabled: Boolean(activeProjectId),
  });

  const activeDraft = useMemo(
    () => (draftsQuery.data ?? []).find((d) => d.role === selectedRoleId && d.kind === "role") ?? null,
    [draftsQuery.data, selectedRoleId]
  );

  const inspectRevId = selectedRevisionId ?? selectedRole?.current_revision ?? null;

  const sceneQuery = useQuery({
    queryKey: ["scene", activeProjectId, inspectRevId],
    queryFn: () =>
      apiRequest<Record<string, unknown>>(
        `/api/v1/projects/${activeProjectId}/revisions/${inspectRevId}/scene`
      ),
    enabled: Boolean(activeProjectId && inspectRevId),
  });

  // Draft local editor state + Undo/Redo
  const [draftLocal, setDraftLocal] = useState<DraftLocalState>(() =>
    parseSceneToLocal(null, selectedRole?.hotspot ?? [6, 4])
  );
  const [draftDirtyLocal, setDraftDirtyLocal] = useState(false);
  const [past, setPast] = useState<DraftLocalState[]>([]);
  const [future, setFuture] = useState<DraftLocalState[]>([]);
  const [backendDraftPreviewUrl, setBackendDraftPreviewUrl] = useState<string | null>(null);
  const [compareTargetRev, setCompareTargetRev] = useState<string | null>(null);

  useEffect(() => {
    const baseData = activeDraft?.data ?? sceneQuery.data ?? null;
    setDraftLocal(parseSceneToLocal(baseData, selectedRole?.hotspot ?? null));
    setDraftDirtyLocal(false);
    setPast([]);
    setFuture([]);
    setBackendDraftPreviewUrl(null);
  }, [selectedRoleId, inspectRevId, activeDraft?.id, sceneQuery.data]);

  const pushDraftEdit = (updater: (prev: DraftLocalState) => DraftLocalState) => {
    setPast((p) => [...p.slice(-24), draftLocal]);
    setFuture([]);
    setDraftLocal((prev) => updater(prev));
    setDraftDirtyLocal(true);
  };

  const handleUndo = () => {
    const prev = past[past.length - 1];
    if (!prev) return;
    setPast((p) => p.slice(0, -1));
    setFuture((f) => [draftLocal, ...f]);
    setDraftLocal(prev);
    setDraftDirtyLocal(true);
  };

  const handleRedo = () => {
    const next = future[0];
    if (!next) return;
    setFuture((f) => f.slice(1));
    setPast((p) => [...p, draftLocal]);
    setDraftLocal(next);
    setDraftDirtyLocal(true);
  };

  // Konva stage sizing & nearest-neighbor
  const containerRef = useRef<HTMLDivElement>(null);
  const stageRef = useRef<Konva.Stage>(null);
  const [stageSize, setStageSize] = useState({ width: 520, height: 420 });

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (entry) {
        setStageSize({
          width: Math.max(240, Math.floor(entry.contentRect.width)),
          height: Math.max(240, Math.floor(entry.contentRect.height)),
        });
      }
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.code === "Space") setSpacePan(true);
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !e.shiftKey) {
        e.preventDefault();
        handleUndo();
      }
      if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === "y" || (e.shiftKey && e.key.toLowerCase() === "z"))) {
        e.preventDefault();
        handleRedo();
      }
      if (e.key === "[") setZoom(zoom - 2);
      if (e.key === "]") setZoom(zoom + 2);
    };
    const onKeyUp = (e: KeyboardEvent) => {
      if (e.code === "Space") setSpacePan(false);
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
    };
  });

  useEffect(() => {
    const st = stageRef.current;
    if (!st) return;
    for (const l of st.getLayers()) {
      const ctx = l.getContext()._context as CanvasRenderingContext2D | undefined;
      if (ctx) ctx.imageSmoothingEnabled = false;
    }
  });

  const artifactUrl = backendDraftPreviewUrl ?? getRolePngArtifactUrl(selectedRole);

  const { blobUrl: canvasImgUrl } = useAuthBlobUrl(artifactUrl, inspectRevId ?? undefined);
  const [konvaImg, setKonvaImg] = useState<HTMLImageElement | null>(null);

  useEffect(() => {
    if (!canvasImgUrl) {
      setKonvaImg(null);
      return;
    }
    const im = new window.Image();
    im.onload = () => setKonvaImg(im);
    im.src = canvasImgUrl;
  }, [canvasImgUrl]);

  // Compare revisions query
  const compareQuery = useQuery({
    queryKey: ["compare", activeProjectId, inspectRevId, compareTargetRev],
    queryFn: () =>
      apiRequest<Record<string, unknown>>(
        `/api/v1/projects/${activeProjectId}/revisions/${inspectRevId}/compare/${compareTargetRev}`
      ),
    enabled: Boolean(activeProjectId && inspectRevId && compareTargetRev && inspectRevId !== compareTargetRev),
  });

  if (!activeProjectId) {
    return (
      <div className="h-full flex items-center justify-center p-6 text-xs" style={{ color: "var(--text-secondary)" }}>
        Hãy mở một project trong &ldquo;Dự án&rdquo; để vào Role Studio.
      </div>
    );
  }

  // API Actions
  const runGenerate = async (targetRoles: RoleId[], candidate = false) => {
    try {
      const job = await apiRequest<Schemas["Job"]>(
        `/api/v1/projects/${activeProjectId}/generate`,
        {
          method: "POST",
          idempotencyKey: newIdempotencyKey(),
          body: { roles: targetRoles, candidate } satisfies Schemas["Generate"],
        }
      );
      setActiveJobId(job.id);
      pushNotice("info", `Đã gửi job generate (${targetRoles.length} role${candidate ? ", candidate" : ""}).`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleToggleLock = async () => {
    if (!selectedRole) return;
    try {
      await apiRequest(`/api/v1/projects/${activeProjectId}/roles/${selectedRole.role}/lock`, {
        method: "PUT",
        body: { version: projectQuery.data?.version ?? 1, locked: !selectedRole.locked } satisfies Schemas["Lock"],
      });
      await qc.invalidateQueries({ queryKey: ["roles", activeProjectId] });
      await qc.invalidateQueries({ queryKey: ["project", activeProjectId] });
      pushNotice("info", selectedRole.locked ? `Đã mở khóa ${selectedRole.role}.` : `Đã khóa ${selectedRole.role}.`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleApproval = async (approved: boolean) => {
    if (!inspectRevId) {
      pushNotice("error", "Role chưa có revision để duyệt.");
      return;
    }
    try {
      await apiRequest(`/api/v1/projects/${activeProjectId}/revisions/${inspectRevId}/approval`, {
        method: "PUT",
        body: { actor: "designer", approved } satisfies Schemas["Approval"],
      });
      await qc.invalidateQueries({ queryKey: ["roles", activeProjectId] });
      await qc.invalidateQueries({ queryKey: ["revisions", activeProjectId, selectedRoleId] });
      pushNotice("success", approved ? `Đã duyệt revision ${inspectRevId.slice(0, 6)}.` : "Đã đánh dấu từ chối revision.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const buildOverridePayload = (): Record<string, unknown> => ({
    override: {
      anchor: [draftLocal.hotspotX, draftLocal.hotspotY],
      offset: [draftLocal.offsetX, draftLocal.offsetY],
      scale: draftLocal.scale,
      rotation: draftLocal.rotation,
    },
  });

  const ensureAndSaveDraft = async (): Promise<Schemas["DraftView"]> => {
    if (activeDraft) {
      const saved = await apiRequest<Schemas["DraftView"]>(
        `/api/v1/projects/${activeProjectId}/drafts/${activeDraft.id}`,
        {
          method: "PUT",
          body: { version: activeDraft.version, data: buildOverridePayload() } satisfies Schemas["Save"],
        }
      );
      await qc.invalidateQueries({ queryKey: ["drafts", activeProjectId] });
      setDraftDirtyLocal(false);
      return saved;
    }
    const created = await apiRequest<Schemas["DraftView"]>(
      `/api/v1/projects/${activeProjectId}/drafts`,
      {
        method: "POST",
        body: {
          role: selectedRoleId as Schemas["Draft"]["role"],
          kind: "role",
          data: buildOverridePayload(),
        } satisfies Schemas["Draft"],
      }
    );
    await qc.invalidateQueries({ queryKey: ["drafts", activeProjectId] });
    setDraftDirtyLocal(false);
    return created;
  };

  const handlePreviewDraft = async () => {
    try {
      const d = await ensureAndSaveDraft();
      const job = await apiRequest<Schemas["Job"]>(
        `/api/v1/projects/${activeProjectId}/drafts/${d.id}/preview`,
        {
          method: "POST",
          idempotencyKey: newIdempotencyKey(),
          body: { version: d.version } satisfies Schemas["Versioned"],
        }
      );
      setActiveJobId(job.id);
      pushNotice("info", "Đang render bản nháp qua Backend...");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleCommitDraft = async () => {
    try {
      const d = await ensureAndSaveDraft();
      const job = await apiRequest<Schemas["Job"]>(
        `/api/v1/projects/${activeProjectId}/drafts/${d.id}/commit`,
        {
          method: "POST",
          idempotencyKey: newIdempotencyKey(),
          body: { version: d.version } satisfies Schemas["Versioned"],
        }
      );
      setActiveJobId(job.id);
      pushNotice("success", "Đã gửi lệnh Commit Draft thành Revision mới.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleDiscardDraft = async () => {
    if (!activeDraft) return;
    try {
      await apiRequest(`/api/v1/projects/${activeProjectId}/drafts/${activeDraft.id}`, {
        method: "DELETE",
        query: { version: activeDraft.version },
      });
      await qc.invalidateQueries({ queryKey: ["drafts", activeProjectId] });
      await qc.invalidateQueries({ queryKey: ["roles", activeProjectId] });
      pushNotice("info", "Đã hủy bản nháp.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleSelectRevision = async (revId: string) => {
    try {
      await apiRequest(`/api/v1/projects/${activeProjectId}/revisions/${revId}/select`, {
        method: "POST",
        body: { version: projectQuery.data?.version ?? 1 } satisfies Schemas["Versioned"],
      });
      setSelectedRevisionId(revId);
      await qc.invalidateQueries({ queryKey: ["roles", activeProjectId] });
      await qc.invalidateQueries({ queryKey: ["project", activeProjectId] });
      pushNotice("success", `Đã chọn revision ${revId.slice(0, 6)} làm bản hiện hành.`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const revisionsList: Array<Record<string, unknown>> = Array.isArray(revisionsQuery.data)
    ? revisionsQuery.data
    : (revisionsQuery.data?.items ?? []);

  const unlockedRoles = ALL_17_ROLES.filter((id) => !roleMap.get(id)?.locked);
  const lockedRolesCount = ALL_17_ROLES.length - unlockedRoles.length;
  const isLocked = Boolean(selectedRole?.locked);

  const canvasPx = 48 * zoom;
  const originX = Math.floor((stageSize.width - canvasPx) / 2) + panX;
  const originY = Math.floor((stageSize.height - canvasPx) / 2) + panY;

  const previewStateLabel = draftDirtyLocal
    ? "Interactive Draft (Chưa render backend)"
    : activeDraft
      ? "Saved Draft"
      : (selectedRole?.approval as { approved?: boolean } | null)?.approved
        ? "Approved Artifact"
        : "Committed Revision";

  return (
    <div className="flex flex-col h-full">
      {/* Generation & Role Action Toolbar */}
      <div
        className="px-3 py-1.5 border-b flex items-center justify-between gap-2 flex-wrap shrink-0"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center gap-1.5 flex-wrap">
          <button
            type="button"
            onClick={() => setConfirmGenAllOpen(true)}
            className="h-7 px-2.5 inline-flex items-center gap-1 rounded text-xs font-medium cursor-pointer"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <Sparkle size={13} aria-hidden="true" />
            <span>Generate All ({unlockedRoles.length} mở)</span>
          </button>

          {selectedForBatch.length > 0 && (
            <button
              type="button"
              onClick={() => runGenerate(selectedForBatch)}
              className="h-7 px-2.5 rounded border text-xs cursor-pointer"
              style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
            >
              Generate Selected ({selectedForBatch.length})
            </button>
          )}

          <button
            type="button"
            disabled={isLocked}
            onClick={() => runGenerate([selectedRoleId as RoleId], false)}
            className="h-7 px-2.5 inline-flex items-center gap-1 rounded border text-xs cursor-pointer disabled:opacity-45"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            <Play size={12} aria-hidden="true" />
            <span>Regenerate {selectedRoleId}</span>
          </button>

          <button
            type="button"
            onClick={() => runGenerate([selectedRoleId as RoleId], true)}
            title="Tạo biến thể candidate mà không ghi đè bản hiện hành/đang khóa"
            className="h-7 px-2.5 rounded border text-xs cursor-pointer"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            + Candidate
          </button>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => handleApproval(true)}
            className="h-7 px-2.5 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{ background: "var(--status-approved-bg)", borderColor: "var(--status-approved)", color: "var(--status-approved)" }}
          >
            <CheckCircle size={13} aria-hidden="true" />
            <span>Approve</span>
          </button>
          <button
            type="button"
            onClick={() => handleApproval(false)}
            className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            <XCircle size={13} aria-hidden="true" />
            <span>Reject</span>
          </button>
          <button
            type="button"
            onClick={handleToggleLock}
            aria-pressed={isLocked}
            className="h-7 px-2.5 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{
              background: isLocked ? "var(--status-locked-bg)" : "var(--surface-elevated)",
              borderColor: isLocked ? "var(--status-locked)" : "var(--border-strong)",
              color: isLocked ? "var(--status-locked)" : "var(--text-primary)",
            }}
          >
            {isLocked ? <Lock size={13} aria-hidden="true" /> : <LockOpen size={13} aria-hidden="true" />}
            <span>{isLocked ? "Mở khóa" : "Khóa"}</span>
          </button>
        </div>
      </div>

      {/* 3-Pane Studio */}
      <PanelGroup direction="horizontal" className="flex-1 min-h-0">
        {/* Left: 17 Roles */}
        <Panel defaultSize={22} minSize={16} maxSize={34}>
          <div className="flex flex-col h-full" style={{ background: "var(--surface-panel)" }}>
            <div className="px-3 py-2 border-b flex items-center justify-between text-xs" style={{ borderColor: "var(--border-subtle)" }}>
              <span className="font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
                17 Roles
              </span>
              <span className="font-mono-tech text-[11px]" style={{ color: "var(--text-muted)" }}>
                {roles.filter((r) => r.current_revision).length}/17
              </span>
            </div>
            <div className="flex-1 overflow-y-auto p-1.5 space-y-1">
              {ALL_17_ROLES.map((roleId) => {
                const r = roleMap.get(roleId);
                const isSelected = roleId === selectedRoleId;
                const checked = selectedForBatch.includes(roleId);
                return (
                  <div
                    key={roleId}
                    className="p-1.5 rounded border flex items-center gap-2"
                    style={{
                      background: isSelected ? "var(--accent-subtle)" : "transparent",
                      borderColor: isSelected ? "var(--accent-primary)" : "transparent",
                    }}
                  >
                    <input
                      type="checkbox"
                      aria-label={`Chọn ${roleId} để generate hàng loạt`}
                      checked={checked}
                      onChange={(e) =>
                        setSelectedForBatch((prev) =>
                          e.target.checked ? [...prev, roleId] : prev.filter((x) => x !== roleId)
                        )
                      }
                    />
                    <div className="w-7 h-7 rounded border shrink-0 bg-checkerboard flex items-center justify-center overflow-hidden" style={{ borderColor: "var(--border-subtle)" }}>
                      <AuthImage
                        src={getRolePngArtifactUrl(r)}
                        alt={roleId}
                        width={24}
                        height={24}
                      />
                    </div>
                    <button
                      type="button"
                      onClick={() => setSelectedRoleId(roleId)}
                      className="flex-1 text-left min-w-0 cursor-pointer"
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-mono-tech text-xs font-medium truncate">{roleId}</span>
                        <span className="text-[10px] truncate" style={{ color: "var(--text-secondary)" }}>
                          {ROLE_LABELS_VI[roleId]?.label}
                        </span>
                      </div>
                      {r && <RoleStatusBadges role={r} compact />}
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        </Panel>

        <PanelResizeHandle className="w-1 hover:bg-blue-500/60" style={{ background: "var(--border-subtle)" }} />

        {/* Center: Canvas + Actual Size Preview */}
        <Panel defaultSize={52} minSize={34}>
          <div className="flex flex-col h-full" style={{ background: "var(--surface-canvas-bg)" }}>
            {/* Canvas Toolbar */}
            <div
              className="px-2.5 py-1.5 border-b flex items-center justify-between gap-2 flex-wrap"
              style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
            >
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => setZoom(zoom - 2)}
                  aria-label="Thu nhỏ canvas"
                  className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                >
                  <MagnifyingGlassMinus size={14} aria-hidden="true" />
                </button>
                <span className="font-mono-tech text-xs px-1 min-w-[36px] text-center">{zoom}×</span>
                <button
                  type="button"
                  onClick={() => setZoom(zoom + 2)}
                  aria-label="Phóng to canvas"
                  className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                >
                  <MagnifyingGlassPlus size={14} aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPanX(0);
                    setPanY(0);
                  }}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                >
                  <HandGrabbing size={13} aria-hidden="true" />
                  <span>Reset</span>
                </button>
              </div>

              <div className="flex items-center gap-1">
                <button
                  type="button"
                  aria-pressed={showGrid}
                  onClick={() => setShowGrid((v) => !v)}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
                  style={{
                    borderColor: showGrid ? "var(--accent-primary)" : "var(--border-subtle)",
                    background: showGrid ? "var(--accent-subtle)" : "var(--surface-elevated)",
                  }}
                >
                  <GridFour size={13} aria-hidden="true" />
                  <span>Grid</span>
                </button>
                <button
                  type="button"
                  aria-pressed={showSafeArea}
                  onClick={() => setShowSafeArea((v) => !v)}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
                  style={{
                    borderColor: showSafeArea ? "var(--accent-primary)" : "var(--border-subtle)",
                    background: showSafeArea ? "var(--accent-subtle)" : "var(--surface-elevated)",
                  }}
                >
                  <Selection size={13} aria-hidden="true" />
                  <span>Safe</span>
                </button>
                <button
                  type="button"
                  aria-pressed={showHotspot}
                  onClick={() => setShowHotspot((v) => !v)}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
                  style={{
                    borderColor: showHotspot ? "var(--accent-primary)" : "var(--border-subtle)",
                    background: showHotspot ? "var(--accent-subtle)" : "var(--surface-elevated)",
                  }}
                >
                  <Crosshair size={13} aria-hidden="true" />
                  <span>Hotspot</span>
                </button>
                <button
                  type="button"
                  aria-pressed={showMask}
                  onClick={() => setShowMask((v) => !v)}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
                  style={{
                    borderColor: showMask ? "var(--accent-primary)" : "var(--border-subtle)",
                    background: showMask ? "var(--accent-subtle)" : "var(--surface-elevated)",
                  }}
                >
                  <Eye size={13} aria-hidden="true" />
                  <span>Mask</span>
                </button>
                <button
                  type="button"
                  aria-pressed={editingHotspot}
                  disabled={isLocked}
                  onClick={() => setEditingHotspot((v) => !v)}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer disabled:opacity-45"
                  style={{
                    borderColor: editingHotspot ? "var(--overlay-hotspot)" : "var(--border-subtle)",
                    background: editingHotspot ? "var(--status-error-bg)" : "var(--surface-elevated)",
                  }}
                >
                  <span>Đặt Hotspot</span>
                </button>
              </div>

              <div className="inline-flex rounded border overflow-hidden" style={{ borderColor: "var(--border-subtle)" }}>
                {(["checker", "light", "dark"] as const).map((bg) => (
                  <button
                    key={bg}
                    type="button"
                    aria-pressed={previewBg === bg}
                    onClick={() => setPreviewBg(bg)}
                    className="h-7 px-2 text-xs cursor-pointer flex items-center gap-1"
                    style={{
                      background: previewBg === bg ? "var(--accent-primary)" : "var(--surface-elevated)",
                      color: previewBg === bg ? "var(--on-accent-primary)" : "var(--text-primary)",
                    }}
                  >
                    <SquareHalf size={11} aria-hidden="true" />
                    <span>{bg === "checker" ? "Caro" : bg === "light" ? "Sáng" : "Tối"}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Stage */}
            <div
              ref={containerRef}
              className="relative flex-1 overflow-hidden select-none"
              style={{ cursor: spacePan ? "grab" : editingHotspot ? "crosshair" : "default" }}
            >
              <div
                className={`absolute pointer-events-none border ${previewBg === "checker" ? "bg-checkerboard" : ""}`}
                style={{
                  left: originX,
                  top: originY,
                  width: canvasPx,
                  height: canvasPx,
                  borderColor: "var(--border-strong)",
                  backgroundColor:
                    previewBg === "light" ? "#ffffff" : previewBg === "dark" ? "#111115" : undefined,
                }}
              />

              <Stage
                ref={stageRef}
                width={stageSize.width}
                height={stageSize.height}
                draggable={spacePan}
                onDragEnd={(e) => {
                  if (spacePan) {
                    setPanX((x) => x + Math.round(e.target.x()));
                    setPanY((y) => y + Math.round(e.target.y()));
                    e.target.position({ x: 0, y: 0 });
                  }
                }}
                onMouseDown={(e) => {
                  if (editingHotspot && !isLocked) {
                    const pos = e.target.getStage()?.getPointerPosition();
                    if (pos) {
                      const hx = Math.max(0, Math.min(47, Math.floor((pos.x - originX) / zoom)));
                      const hy = Math.max(0, Math.min(47, Math.floor((pos.y - originY) / zoom)));
                      pushDraftEdit((prev) => ({ ...prev, hotspotX: hx, hotspotY: hy }));
                      setEditingHotspot(false);
                    }
                  }
                }}
              >
                <KonvaLayer>
                  <Group x={originX} y={originY}>
                    {konvaImg && (
                      <KonvaImage
                        image={konvaImg}
                        x={draftLocal.offsetX * zoom}
                        y={draftLocal.offsetY * zoom}
                        width={48 * zoom * draftLocal.scale}
                        height={48 * zoom * draftLocal.scale}
                        rotation={draftLocal.rotation}
                      />
                    )}
                    {showMask && (
                      <Rect
                        x={4 * zoom}
                        y={4 * zoom}
                        width={40 * zoom}
                        height={40 * zoom}
                        fill="rgba(34, 197, 94, 0.10)"
                        stroke="#22c55e"
                        strokeWidth={1}
                        listening={false}
                      />
                    )}
                    {showGrid && zoom >= 4 && (
                      <Group listening={false}>
                        {Array.from({ length: 47 }, (_, i) => {
                          const p = (i + 1) * zoom;
                          return (
                            <Group key={i}>
                              <Line points={[p, 0, p, canvasPx]} stroke="rgba(148,163,184,0.2)" strokeWidth={1} />
                              <Line points={[0, p, canvasPx, p]} stroke="rgba(148,163,184,0.2)" strokeWidth={1} />
                            </Group>
                          );
                        })}
                      </Group>
                    )}
                    {showSafeArea && (
                      <Rect
                        x={4 * zoom}
                        y={4 * zoom}
                        width={40 * zoom}
                        height={40 * zoom}
                        stroke="#38bdf8"
                        strokeWidth={1}
                        dash={[4, 4]}
                        listening={false}
                      />
                    )}
                    {showHotspot && (
                      <Group listening={false}>
                        <Line
                          points={[(draftLocal.hotspotX + 0.5) * zoom, 0, (draftLocal.hotspotX + 0.5) * zoom, canvasPx]}
                          stroke="#f43f5e"
                          strokeWidth={1}
                          opacity={0.8}
                        />
                        <Line
                          points={[0, (draftLocal.hotspotY + 0.5) * zoom, canvasPx, (draftLocal.hotspotY + 0.5) * zoom]}
                          stroke="#f43f5e"
                          strokeWidth={1}
                          opacity={0.8}
                        />
                        <Rect
                          x={draftLocal.hotspotX * zoom}
                          y={draftLocal.hotspotY * zoom}
                          width={zoom}
                          height={zoom}
                          stroke="#f43f5e"
                          strokeWidth={1.5}
                        />
                      </Group>
                    )}
                  </Group>
                </KonvaLayer>
              </Stage>

              <div
                className="absolute bottom-2 left-2 right-2 flex items-center justify-between px-2.5 py-1 rounded text-[11px] font-mono-tech pointer-events-none"
                style={{ background: "rgba(20, 20, 23, 0.85)", color: "#fafafa", border: "1px solid var(--border-subtle)" }}
              >
                <span>
                  {selectedRoleId} · Hotspot: ({draftLocal.hotspotX}, {draftLocal.hotspotY})
                </span>
                <span>{previewStateLabel}</span>
              </div>
            </div>

            <ActualSizePreview
              artifactUrl={artifactUrl}
              previewBg={previewBg}
              label={previewStateLabel}
              cacheBust={inspectRevId ?? undefined}
            />
          </div>
        </Panel>

        <PanelResizeHandle className="w-1 hover:bg-blue-500/60" style={{ background: "var(--border-subtle)" }} />

        {/* Right: Inspector, Draft & Revisions */}
        <Panel defaultSize={26} minSize={20} maxSize={38}>
          <div className="flex flex-col h-full" style={{ background: "var(--surface-panel)" }}>
            <Tabs.Root defaultValue="draft" className="flex flex-col h-full">
              <Tabs.List className="flex border-b px-2 pt-1.5 gap-1" style={{ borderColor: "var(--border-subtle)" }}>
                <Tabs.Trigger
                  value="draft"
                  className="px-2.5 py-1.5 text-xs font-medium cursor-pointer data-[state=active]:border-b-2"
                  style={{ borderColor: "var(--accent-primary)" }}
                >
                  Draft & Inspector
                </Tabs.Trigger>
                <Tabs.Trigger
                  value="revisions"
                  className="px-2.5 py-1.5 text-xs font-medium cursor-pointer data-[state=active]:border-b-2"
                  style={{ borderColor: "var(--accent-primary)" }}
                >
                  Revisions ({revisionsList.length})
                </Tabs.Trigger>
              </Tabs.List>

              <Tabs.Content value="draft" className="flex-1 overflow-y-auto p-3 space-y-3">
                {selectedRole && <RoleStatusBadges role={selectedRole} />}

                {/* Draft Undo/Redo */}
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[11px] font-medium" style={{ color: "var(--text-secondary)" }}>
                    Chỉnh sửa Draft cục bộ
                  </span>
                  <div className="flex gap-1">
                    <button
                      type="button"
                      disabled={past.length === 0}
                      onClick={handleUndo}
                      aria-label="Hoàn tác draft"
                      className="h-6 w-6 inline-flex items-center justify-center rounded border cursor-pointer disabled:opacity-35"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                    >
                      <ArrowCounterClockwise size={12} aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      disabled={future.length === 0}
                      onClick={handleRedo}
                      aria-label="Làm lại draft"
                      className="h-6 w-6 inline-flex items-center justify-center rounded border cursor-pointer disabled:opacity-35"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                    >
                      <ArrowClockwise size={12} aria-hidden="true" />
                    </button>
                  </div>
                </div>

                {/* Hotspot */}
                <div className="grid grid-cols-2 gap-2">
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Hotspot X</span>
                    <input
                      type="number"
                      min={0}
                      max={47}
                      disabled={isLocked}
                      value={draftLocal.hotspotX}
                      onChange={(e) =>
                        pushDraftEdit((p) => ({
                          ...p,
                          hotspotX: Math.max(0, Math.min(47, Math.round(Number(e.target.value)))),
                        }))
                      }
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Hotspot Y</span>
                    <input
                      type="number"
                      min={0}
                      max={47}
                      disabled={isLocked}
                      value={draftLocal.hotspotY}
                      onChange={(e) =>
                        pushDraftEdit((p) => ({
                          ...p,
                          hotspotY: Math.max(0, Math.min(47, Math.round(Number(e.target.value)))),
                        }))
                      }
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Offset X</span>
                    <input
                      type="number"
                      disabled={isLocked}
                      value={draftLocal.offsetX}
                      onChange={(e) => pushDraftEdit((p) => ({ ...p, offsetX: Number(e.target.value) }))}
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Offset Y</span>
                    <input
                      type="number"
                      disabled={isLocked}
                      value={draftLocal.offsetY}
                      onChange={(e) => pushDraftEdit((p) => ({ ...p, offsetY: Number(e.target.value) }))}
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Scale</span>
                    <input
                      type="number"
                      step={0.05}
                      min={0.5}
                      max={2}
                      disabled={isLocked}
                      value={draftLocal.scale}
                      onChange={(e) => pushDraftEdit((p) => ({ ...p, scale: Number(e.target.value) }))}
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Xoay (deg)</span>
                    <input
                      type="number"
                      disabled={isLocked}
                      value={draftLocal.rotation}
                      onChange={(e) => pushDraftEdit((p) => ({ ...p, rotation: Number(e.target.value) }))}
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                </div>

                {/* Scene Layers (Read from Backend Scene v2) */}
                <div className="space-y-1.5 border-t pt-2.5" style={{ borderColor: "var(--border-subtle)" }}>
                  <span className="text-[11px] font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
                    Scene Layers ({draftLocal.nodes.length})
                  </span>
                  {draftLocal.nodes.length === 0 ? (
                    <p className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      Role chưa có Scene v2 hoặc chưa được generate.
                    </p>
                  ) : (
                    draftLocal.nodes.map((node) => (
                      <div
                        key={node.id}
                        className="p-2 rounded border flex items-center justify-between text-xs"
                        style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                      >
                        <div className="min-w-0">
                          <div className="font-mono-tech truncate">{node.name}</div>
                          <div className="text-[10px]" style={{ color: "var(--text-secondary)" }}>
                            {node.functional ? "Functional (Protected)" : "Decorative"} · Opacity {Math.round(node.opacity * 100)}%
                          </div>
                        </div>
                        {node.functional && <Lock size={12} style={{ color: "var(--status-locked)" }} aria-hidden="true" />}
                      </div>
                    ))
                  )}
                </div>

                {/* Draft Lifecycle Actions */}
                <div className="space-y-1.5 border-t pt-2.5" style={{ borderColor: "var(--border-subtle)" }}>
                  <div className="grid grid-cols-2 gap-1.5">
                    <button
                      type="button"
                      disabled={isLocked}
                      onClick={ensureAndSaveDraft}
                      className="h-7 px-2 inline-flex items-center justify-center gap-1 rounded border text-xs cursor-pointer disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    >
                      <FloppyDisk size={13} aria-hidden="true" />
                      <span>Lưu Draft</span>
                    </button>
                    <button
                      type="button"
                      disabled={isLocked}
                      onClick={handlePreviewDraft}
                      className="h-7 px-2 rounded border text-xs cursor-pointer disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    >
                      Render Draft
                    </button>
                  </div>
                  <div className="grid grid-cols-2 gap-1.5">
                    <button
                      type="button"
                      disabled={isLocked}
                      onClick={handleCommitDraft}
                      className="h-7 px-2 rounded text-xs font-medium cursor-pointer disabled:opacity-45"
                      style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
                    >
                      Commit Revision
                    </button>
                    <button
                      type="button"
                      disabled={!activeDraft || isLocked}
                      onClick={handleDiscardDraft}
                      className="h-7 px-2 inline-flex items-center justify-center gap-1 rounded border text-xs cursor-pointer disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)", color: "var(--status-error)" }}
                    >
                      <Trash size={12} aria-hidden="true" />
                      <span>Hủy Draft</span>
                    </button>
                  </div>
                </div>
              </Tabs.Content>

              <Tabs.Content value="revisions" className="flex-1 overflow-y-auto p-3 space-y-2">
                {revisionsList.length === 0 && (
                  <p className="text-xs text-center py-4" style={{ color: "var(--text-muted)" }}>
                    Chưa có revision nào.
                  </p>
                )}
                {revisionsList.map((rev) => {
                  const revId = String(rev.id ?? "");
                  const isCurrent = revId === selectedRole?.current_revision;
                  const isInspecting = revId === inspectRevId;
                  return (
                    <div
                      key={revId}
                      className="p-2 rounded border space-y-1.5 text-xs"
                      style={{
                        background: isInspecting ? "var(--accent-subtle)" : "var(--surface-elevated)",
                        borderColor: isInspecting ? "var(--accent-primary)" : "var(--border-subtle)",
                      }}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono-tech font-medium">{revId.slice(0, 10)}</span>
                        {isCurrent && (
                          <span className="text-[10px] px-1.5 py-0.5 rounded" style={{ background: "var(--status-approved-bg)", color: "var(--status-approved)" }}>
                            Current
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setSelectedRevisionId(revId)}
                          className="h-6 px-2 rounded border text-[11px] cursor-pointer"
                          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
                        >
                          Xem
                        </button>
                        {!isCurrent && (
                          <button
                            type="button"
                            disabled={isLocked}
                            onClick={() => handleSelectRevision(revId)}
                            className="h-6 px-2 rounded border text-[11px] cursor-pointer disabled:opacity-45"
                            style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
                          >
                            Khôi phục
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => setCompareTargetRev(revId)}
                          className="h-6 px-2 inline-flex items-center gap-1 rounded border text-[11px] cursor-pointer"
                          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
                        >
                          <GitDiff size={11} aria-hidden="true" />
                          <span>So sánh</span>
                        </button>
                      </div>
                    </div>
                  );
                })}

                {compareTargetRev && compareQuery.data && (
                  <div className="p-2 rounded border text-[11px] space-y-1" style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}>
                    <div className="font-semibold">Kết quả so sánh với {compareTargetRev.slice(0, 8)}</div>
                    <pre className="overflow-auto max-h-40 font-mono-tech text-[10px]">
                      {JSON.stringify(compareQuery.data, null, 2)}
                    </pre>
                  </div>
                )}
              </Tabs.Content>
            </Tabs.Root>
          </div>
        </Panel>
      </PanelGroup>

      {/* Confirm Generate All Unlocked */}
      <Dialog.Root open={confirmGenAllOpen} onOpenChange={setConfirmGenAllOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/60 z-40" />
          <Dialog.Content
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[420px] max-w-[92vw] rounded-lg border p-4 z-50 space-y-3"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <Dialog.Title className="text-sm font-semibold">Xác nhận Generate All Unlocked</Dialog.Title>
            <Dialog.Description className="text-xs" style={{ color: "var(--text-secondary)" }}>
              Backend sẽ sinh <strong>{unlockedRoles.length} role chưa khóa</strong>. Toàn bộ{" "}
              <strong>{lockedRolesCount} role đang khóa</strong> sẽ được giữ nguyên tuyệt đối.
            </Dialog.Description>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setConfirmGenAllOpen(false)}
                className="h-8 px-3 rounded border text-xs cursor-pointer"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              >
                Hủy
              </button>
              <button
                type="button"
                onClick={() => {
                  setConfirmGenAllOpen(false);
                  runGenerate(unlockedRoles);
                }}
                className="h-8 px-3 rounded text-xs font-medium cursor-pointer"
                style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
              >
                Bắt đầu Generate
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
