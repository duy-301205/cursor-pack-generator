import { useEffect, useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowsClockwise,
  CaretLeft,
  CaretRight,
  Lock,
  Pause,
  Play,
  Sparkle,
} from "@phosphor-icons/react";
import { apiRequest, formatApiErrorVi, newIdempotencyKey } from "../../api/client";
import { useCapabilities, useRoles } from "../../api/hooks";
import type { Schemas } from "../../api/api.generated";
import { ROLE_LABELS_VI, type RoleId } from "../../app/locale/vi";
import { useWorkspaceStore } from "../../app/store/workspaceStore";
import { ActualSizePreview } from "../../components/ActualSizePreview";
import { AuthImage } from "../../components/AuthImage";

const DEFAULT_ANIMATED_ROLES = ["busy", "working", "link"];

export function AnimationStudio() {
  const qc = useQueryClient();
  const {
    activeProjectId,
    selectedRoleId,
    selectedAnimationFrame,
    previewBg,
    setSelectedRoleId,
    setSelectedAnimationFrame,
    setPreviewBg,
    setActiveJobId,
    pushNotice,
  } = useWorkspaceStore();

  const capabilitiesQuery = useCapabilities();
  const rolesQuery = useRoles(activeProjectId);
  const roles = rolesQuery.data ?? [];

  const animatedRoleIds = useMemo(() => {
    const fromRoles = roles
      .filter((r) => DEFAULT_ANIMATED_ROLES.includes(r.role) || Boolean(r.animation_revision))
      .map((r) => r.role);
    return fromRoles.length > 0 ? fromRoles : DEFAULT_ANIMATED_ROLES;
  }, [roles]);

  const currentAnimRoleId = animatedRoleIds.includes(selectedRoleId)
    ? selectedRoleId
    : animatedRoleIds[0] || "busy";

  const roleView = roles.find((r) => r.role === currentAnimRoleId);
  const animRevId = roleView?.animation_revision ?? null;

  const playbackQuery = useQuery({
    queryKey: ["playback", activeProjectId, animRevId],
    queryFn: () =>
      apiRequest<Schemas["Playback"]>(
        `/api/v1/projects/${activeProjectId}/revisions/${animRevId}/playback`
      ),
    enabled: Boolean(activeProjectId && animRevId),
  });

  const behaviors = capabilitiesQuery.data?.animation?.behaviors ?? {};
  const behaviorKeys = Object.keys(behaviors);
  const presets = capabilitiesQuery.data?.animation?.presets ?? {};
  const presetKeys = Object.keys(presets);

  const [selectedBehavior, setSelectedBehavior] = useState<string>("orbit");
  const [selectedPreset, setSelectedPreset] = useState<string>("");
  const [paramValues, setParamValues] = useState<Record<string, number | string | boolean>>({});
  const [durationJiffies, setDurationJiffies] = useState<number>(6);
  const [frameCount, setFrameCount] = useState<number>(12);

  // Sync default parameter values whenever behavior changes
  useEffect(() => {
    const meta = behaviors[selectedBehavior];
    if (!meta) return;
    const next: Record<string, number | string | boolean> = {};
    for (const [k, schema] of Object.entries(meta.parameters ?? {})) {
      if (schema.default !== undefined) next[k] = schema.default;
      else if (schema.minimum !== undefined) next[k] = schema.minimum;
      else next[k] = 0;
    }
    setParamValues(next);
  }, [selectedBehavior, capabilitiesQuery.data]);

  // Decoded ANI playback timer using real backend steps & duration_ms
  const [isPlaying, setIsPlaying] = useState(true);
  const [loop, setLoop] = useState(true);
  const [stepIdx, setStepIdx] = useState(0);

  const playback = playbackQuery.data;
  const steps = playback?.steps ?? [];
  const physicalFrames = playback?.physical_frames ?? [];
  const frameByIndex = useMemo(
    () => new Map(physicalFrames.map((f) => [f.index, f])),
    [physicalFrames]
  );

  useEffect(() => {
    setStepIdx(selectedAnimationFrame < steps.length ? selectedAnimationFrame : 0);
  }, [animRevId, steps.length]);

  useEffect(() => {
    if (!isPlaying || steps.length === 0) return;
    const currentStep = steps[stepIdx];
    const delayMs = Math.max(16, currentStep?.duration_ms ?? 100);
    const timer = window.setTimeout(() => {
      const next = stepIdx + 1;
      if (next >= steps.length) {
        if (loop) {
          setStepIdx(0);
          setSelectedAnimationFrame(0);
        } else {
          setIsPlaying(false);
        }
      } else {
        setStepIdx(next);
        setSelectedAnimationFrame(next);
      }
    }, delayMs);
    return () => window.clearTimeout(timer);
  }, [isPlaying, stepIdx, steps, loop, setSelectedAnimationFrame]);

  if (!activeProjectId) {
    return (
      <div className="h-full flex items-center justify-center p-6 text-xs" style={{ color: "var(--text-secondary)" }}>
        Hãy mở một project trong &ldquo;Dự án&rdquo; để vào Animation Studio.
      </div>
    );
  }

  const activeStep = steps[stepIdx];
  const activePhysicalFrame = activeStep ? frameByIndex.get(activeStep.frame) : physicalFrames[0];
  const totalDurationMs = steps.reduce((acc, s) => acc + s.duration_ms, 0);
  const firstStepFrame = steps[0] ? frameByIndex.get(steps[0].frame) : undefined;
  const lastStepFrame = steps.length > 0 ? frameByIndex.get(steps[steps.length - 1]!.frame) : undefined;

  const handleRenderAnimation = async (candidate = false) => {
    try {
      const specPayload: Record<string, unknown> = {
        schema_version: 1,
        role: currentAnimRoleId,
        frame_count: frameCount,
        default_jiffies: durationJiffies,
        preset: selectedPreset || undefined,
        motion: {
          behavior: selectedBehavior,
          parameters: paramValues,
        },
      };
      const job = await apiRequest<Schemas["Job"]>(
        `/api/v1/projects/${activeProjectId}/roles/${currentAnimRoleId}/animation`,
        {
          method: "POST",
          idempotencyKey: newIdempotencyKey(),
          body: { spec: specPayload, candidate } satisfies Schemas["Animate"],
        }
      );
      setActiveJobId(job.id);
      pushNotice("info", `Đã gửi job render Animation & ANI cho ${currentAnimRoleId}.`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleApproveAnimation = async (approved: boolean) => {
    if (!animRevId) return;
    try {
      await apiRequest(`/api/v1/projects/${activeProjectId}/revisions/${animRevId}/approval`, {
        method: "PUT",
        body: { actor: "designer", approved } satisfies Schemas["Approval"],
      });
      await qc.invalidateQueries({ queryKey: ["roles", activeProjectId] });
      pushNotice("success", approved ? `Đã duyệt Animation ${currentAnimRoleId}.` : "Đã bỏ duyệt Animation.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const behaviorMeta = behaviors[selectedBehavior];
  const paramEntries = Object.entries(behaviorMeta?.parameters ?? {});

  return (
    <div className="flex flex-col h-full">
      {/* Top Bar: Animated Role Selector & Actions */}
      <div
        className="px-3 py-1.5 border-b flex items-center justify-between gap-2 flex-wrap shrink-0"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center gap-1.5">
          <span className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
            Role động:
          </span>
          {animatedRoleIds.map((rid) => (
            <button
              key={rid}
              type="button"
              aria-pressed={rid === currentAnimRoleId}
              onClick={() => setSelectedRoleId(rid)}
              className="h-7 px-2.5 rounded border font-mono-tech text-xs cursor-pointer"
              style={{
                borderColor: rid === currentAnimRoleId ? "var(--accent-primary)" : "var(--border-subtle)",
                background: rid === currentAnimRoleId ? "var(--accent-subtle)" : "var(--surface-elevated)",
              }}
            >
              {rid}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={Boolean(roleView?.locked)}
            onClick={() => handleRenderAnimation(false)}
            className="h-7 px-3 inline-flex items-center gap-1.5 rounded text-xs font-medium cursor-pointer disabled:opacity-45"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <Sparkle size={13} aria-hidden="true" />
            <span>Render ANI Thật</span>
          </button>
          <button
            type="button"
            onClick={() => handleRenderAnimation(true)}
            className="h-7 px-2.5 rounded border text-xs cursor-pointer"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            + Candidate
          </button>
          {animRevId && (
            <button
              type="button"
              onClick={() => handleApproveAnimation(true)}
              className="h-7 px-2.5 rounded border text-xs cursor-pointer"
              style={{
                background: "var(--status-approved-bg)",
                borderColor: "var(--status-approved)",
                color: "var(--status-approved)",
              }}
            >
              Approve ANI
            </button>
          )}
        </div>
      </div>

      {/* Main 3-Column Area */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-3 p-3 min-h-0 overflow-y-auto">
        {/* Left: Dynamic Motion Parameter Inspector */}
        <section
          className="lg:col-span-4 rounded-lg border p-3 space-y-3 overflow-y-auto"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
              Dynamic Motion Inspector
            </h2>
            <span className="text-[10px] font-mono-tech" style={{ color: "var(--text-muted)" }}>
              Schema-driven
            </span>
          </div>

          {/* Static Layer Constraint Notice */}
          <div
            className="p-2 rounded border text-[11px] flex items-center gap-2"
            style={{ background: "var(--status-locked-bg)", borderColor: "var(--status-locked)", color: "var(--status-locked)" }}
          >
            <Lock size={14} className="shrink-0" aria-hidden="true" />
            <span>
              {currentAnimRoleId === "working"
                ? "Mũi tên chức năng & hotspot của working được khóa tĩnh theo engine."
                : currentAnimRoleId === "link"
                  ? "Bàn tay & đầu ngón trỏ của link được khóa tĩnh theo engine."
                  : `Constraint: ${behaviorMeta?.constraints ?? "Fixed hotspot & protected functional area"}`}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: "var(--text-secondary)" }}>Motion Behavior</span>
              <select
                value={selectedBehavior}
                onChange={(e) => setSelectedBehavior(e.target.value)}
                className="h-8 px-2 rounded border text-xs"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              >
                {(behaviorKeys.length > 0 ? behaviorKeys : ["orbit", "oscillate", "rotate", "pulse"]).map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: "var(--text-secondary)" }}>Preset (Tùy chọn)</span>
              <select
                value={selectedPreset}
                onChange={(e) => setSelectedPreset(e.target.value)}
                className="h-8 px-2 rounded border text-xs"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              >
                <option value="">-- Tùy chỉnh --</option>
                {presetKeys.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {/* Dynamic Parameters generated from Backend Capabilities */}
          <div className="space-y-2.5 border-t pt-2.5" style={{ borderColor: "var(--border-subtle)" }}>
            <div className="text-[11px] font-medium" style={{ color: "var(--text-secondary)" }}>
              Thông số Behavior ({behaviorMeta?.channels?.join(", ") ?? "auto"})
            </div>
            {paramEntries.length === 0 ? (
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                Behavior không khai báo tham số tùy biến thêm.
              </p>
            ) : (
              paramEntries.map(([paramKey, schema]) => {
                const val = paramValues[paramKey] ?? schema.default ?? 0;
                if (typeof val === "boolean" || schema.type === "boolean") {
                  return (
                    <label key={paramKey} className="flex items-center justify-between text-xs cursor-pointer">
                      <span>{paramKey}</span>
                      <input
                        type="checkbox"
                        checked={Boolean(val)}
                        onChange={(e) =>
                          setParamValues((prev) => ({ ...prev, [paramKey]: e.target.checked }))
                        }
                      />
                    </label>
                  );
                }

                if (schema.enum && schema.enum.length > 0) {
                  return (
                    <label key={paramKey} className="flex flex-col gap-1 text-xs">
                      <span>{paramKey}</span>
                      <select
                        value={String(val)}
                        onChange={(e) =>
                          setParamValues((prev) => ({ ...prev, [paramKey]: e.target.value }))
                        }
                        className="h-7 px-2 rounded border text-xs"
                        style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                      >
                        {schema.enum.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    </label>
                  );
                }

                const min = schema.minimum ?? -24;
                const max = schema.maximum ?? 24;
                const step = schema.step ?? (Number.isInteger(min) && Number.isInteger(max) && max - min >= 2 ? 1 : 0.1);

                return (
                  <label key={paramKey} className="flex flex-col gap-1 text-xs">
                    <div className="flex items-center justify-between">
                      <span>{paramKey}</span>
                      <span className="font-mono-tech text-[11px]" style={{ color: "var(--text-secondary)" }}>
                        {String(val)}
                        {schema.unit ? ` ${schema.unit}` : ""}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <input
                        type="range"
                        min={min}
                        max={max}
                        step={step}
                        value={Number(val)}
                        onChange={(e) =>
                          setParamValues((prev) => ({ ...prev, [paramKey]: Number(e.target.value) }))
                        }
                        className="flex-1 cursor-pointer"
                      />
                      <input
                        type="number"
                        min={min}
                        max={max}
                        step={step}
                        value={Number(val)}
                        onChange={(e) =>
                          setParamValues((prev) => ({ ...prev, [paramKey]: Number(e.target.value) }))
                        }
                        className="w-16 h-7 px-1.5 rounded border font-mono-tech text-xs"
                        style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                      />
                    </div>
                  </label>
                );
              })
            )}
          </div>

          {/* Timing Profile (Not hard-coded to 12 frames) */}
          <div className="grid grid-cols-2 gap-2 border-t pt-2.5" style={{ borderColor: "var(--border-subtle)" }}>
            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: "var(--text-secondary)" }}>Physical Frames</span>
              <input
                type="number"
                min={2}
                max={48}
                value={frameCount}
                onChange={(e) => setFrameCount(Math.max(2, Number(e.target.value)))}
                className="h-7 px-2 rounded border font-mono-tech text-xs"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              />
            </label>
            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: "var(--text-secondary)" }}>Jiffies / Step</span>
              <input
                type="number"
                min={1}
                max={60}
                value={durationJiffies}
                onChange={(e) => setDurationJiffies(Math.max(1, Number(e.target.value)))}
                className="h-7 px-2 rounded border font-mono-tech text-xs"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              />
            </label>
          </div>
        </section>

        {/* Center: Decoded ANI Playback Viewport */}
        <section
          className="lg:col-span-5 rounded-lg border flex flex-col overflow-hidden"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <div
            className="px-3 py-2 border-b flex items-center justify-between text-xs"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <span className="font-semibold">
              {playback ? "Decoded ANI Playback (Backend thật)" : "Chưa có ANI Revision"}
            </span>
            <div className="flex gap-1">
              {(["checker", "light", "dark"] as const).map((bg) => (
                <button
                  key={bg}
                  type="button"
                  aria-pressed={previewBg === bg}
                  onClick={() => setPreviewBg(bg)}
                  className="px-2 py-0.5 rounded border text-[11px] cursor-pointer"
                  style={{
                    borderColor: previewBg === bg ? "var(--accent-primary)" : "var(--border-subtle)",
                    background: previewBg === bg ? "var(--accent-subtle)" : "var(--surface-elevated)",
                  }}
                >
                  {bg === "checker" ? "Caro" : bg === "light" ? "Sáng" : "Tối"}
                </button>
              ))}
            </div>
          </div>

          <div className="flex-1 flex flex-col items-center justify-center p-4 gap-3" style={{ background: "var(--surface-canvas-bg)" }}>
            {!animRevId ? (
              <p className="text-xs text-center" style={{ color: "var(--text-secondary)" }}>
                Role <strong>{currentAnimRoleId}</strong> ({ROLE_LABELS_VI[currentAnimRoleId as RoleId]?.label}) chưa được render Animation.
                <br />
                Nhấn &ldquo;Render ANI Thật&rdquo; để Backend tạo AnimationSpec, FrameSet và file .ani.
              </p>
            ) : (
              <>
                <div
                  className={`relative border ${previewBg === "checker" ? "bg-checkerboard" : ""}`}
                  style={{
                    width: 192,
                    height: 192,
                    borderColor: "var(--border-strong)",
                    backgroundColor:
                      previewBg === "light" ? "#ffffff" : previewBg === "dark" ? "#111115" : undefined,
                  }}
                >
                  <AuthImage
                    src={activePhysicalFrame?.url}
                    alt={`ANI Frame ${activeStep?.frame ?? 0}`}
                    className="w-full h-full"
                    cacheBust={animRevId}
                  />
                </div>
                <div className="font-mono-tech text-[11px]" style={{ color: "var(--text-secondary)" }}>
                  Step {stepIdx + 1}/{steps.length} · Physical Frame #{activeStep?.frame ?? 0} ·{" "}
                  {activeStep?.timestamp_ms ?? 0}ms / {totalDurationMs}ms · Hotspot (
                  {activeStep?.hotspot?.[0] ?? 0}, {activeStep?.hotspot?.[1] ?? 0})
                </div>
              </>
            )}
          </div>

          <ActualSizePreview
            artifactUrl={activePhysicalFrame?.url}
            previewBg={previewBg}
            label="Decoded ANI Frame"
            cacheBust={animRevId ?? undefined}
          />
        </section>

        {/* Right: Seam Check & ANI Header Metadata */}
        <section
          className="lg:col-span-3 rounded-lg border p-3 space-y-3 overflow-y-auto"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
            Loop & Header Inspection
          </h2>

          {playback ? (
            <>
              <div className="flex items-center justify-center gap-3 py-2">
                <div className="flex flex-col items-center gap-1">
                  <div className="w-16 h-16 border bg-checkerboard" style={{ borderColor: "var(--border-strong)" }}>
                    <AuthImage src={lastStepFrame?.url} alt="Last step" className="w-full h-full" />
                  </div>
                  <span className="text-[10px] font-mono-tech">Last Step</span>
                </div>
                <span className="text-xs">→</span>
                <div className="flex flex-col items-center gap-1">
                  <div className="w-16 h-16 border bg-checkerboard" style={{ borderColor: "var(--border-strong)" }}>
                    <AuthImage src={firstStepFrame?.url} alt="First step" className="w-full h-full" />
                  </div>
                  <span className="text-[10px] font-mono-tech">First Step</span>
                </div>
              </div>

              <div className="p-2 rounded border text-[11px] font-mono-tech space-y-1" style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}>
                <div>preview_kind: {playback.preview_kind}</div>
                <div>physical_frames: {playback.header.physical_frames ?? physicalFrames.length}</div>
                <div>steps: {playback.header.steps ?? steps.length}</div>
                <div>duration_jiffies: {playback.duration_jiffies}</div>
              </div>
            </>
          ) : (
            <p className="text-xs" style={{ color: "var(--text-muted)" }}>
              Chưa có dữ liệu `anih` header từ Backend.
            </p>
          )}
        </section>
      </div>

      {/* Bottom Timeline & Playback Strip */}
      <div
        className="border-t p-2.5 space-y-2 shrink-0"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={steps.length === 0}
              onClick={() => {
                setIsPlaying(false);
                const prev = ((stepIdx - 1) % steps.length + steps.length) % steps.length;
                setStepIdx(prev);
                setSelectedAnimationFrame(prev);
              }}
              aria-label="Step trước"
              className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer disabled:opacity-40"
              style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
            >
              <CaretLeft size={14} aria-hidden="true" />
            </button>
            <button
              type="button"
              disabled={steps.length === 0}
              onClick={() => setIsPlaying((p) => !p)}
              className="h-7 px-3 inline-flex items-center gap-1 rounded text-xs font-medium cursor-pointer disabled:opacity-40"
              style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
            >
              {isPlaying ? <Pause size={13} aria-hidden="true" /> : <Play size={13} aria-hidden="true" />}
              <span>{isPlaying ? "Tạm dừng" : "Phát"}</span>
            </button>
            <button
              type="button"
              disabled={steps.length === 0}
              onClick={() => {
                setIsPlaying(false);
                const next = (stepIdx + 1) % steps.length;
                setStepIdx(next);
                setSelectedAnimationFrame(next);
              }}
              aria-label="Step tiếp"
              className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer disabled:opacity-40"
              style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
            >
              <CaretRight size={14} aria-hidden="true" />
            </button>
          </div>

          <button
            type="button"
            aria-pressed={loop}
            onClick={() => setLoop((v) => !v)}
            className="h-7 px-2.5 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{
              borderColor: loop ? "var(--accent-primary)" : "var(--border-subtle)",
              background: loop ? "var(--accent-subtle)" : "var(--surface-elevated)",
            }}
          >
            <ArrowsClockwise size={13} aria-hidden="true" />
            <span>Loop</span>
          </button>
        </div>

        {/* Dynamic Playback Steps Strip */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          {steps.map((st, idx) => {
            const pf = frameByIndex.get(st.frame);
            const active = idx === stepIdx;
            return (
              <button
                key={st.step}
                type="button"
                onClick={() => {
                  setIsPlaying(false);
                  setStepIdx(idx);
                  setSelectedAnimationFrame(idx);
                }}
                className="flex flex-col items-center p-1 rounded border shrink-0 cursor-pointer"
                style={{
                  borderColor: active ? "var(--accent-primary)" : "var(--border-subtle)",
                  background: active ? "var(--accent-subtle)" : "var(--surface-elevated)",
                }}
              >
                <div className="w-9 h-9 bg-checkerboard">
                  <AuthImage src={pf?.url} alt={`Step ${st.step}`} className="w-full h-full" />
                </div>
                <span className="text-[10px] font-mono-tech mt-0.5">
                  s{st.step}·f{st.frame}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
