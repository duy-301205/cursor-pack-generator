import { useEffect } from "react";
import {
  ArrowsClockwise,
  CaretLeft,
  CaretRight,
  Lock,
  Pause,
  Play,
  Stack,
} from "@phosphor-icons/react";
import { useStudioStore } from "../store/studioStore";

const FIXTURE_FRAMES = Array.from(
  { length: 12 },
  (_, i) => `/fixtures/busy-frame-${String(i).padStart(2, "0")}.png`
);

export function AnimationStudioSpike() {
  const {
    isPlaying,
    loop,
    onionSkin,
    durationMs,
    currentTimeMs,
    motionParams,
    previewBg,
    setIsPlaying,
    setCurrentTimeMs,
    stepFrame,
    toggleAnimationFlag,
    updateMotionParams,
  } = useStudioStore();

  useEffect(() => {
    if (!isPlaying) return;
    let last = performance.now();
    let rafId = 0;

    const tick = (now: number) => {
      const dt = (now - last) * motionParams.speedMultiplier;
      last = now;
      setCurrentTimeMs(useStudioStore.getState().currentTimeMs + dt);
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [isPlaying, motionParams.speedMultiplier, setCurrentTimeMs]);

  const frameDurationMs = durationMs / 12;
  const currentFrameIdx = Math.min(11, Math.floor(currentTimeMs / frameDurationMs));
  const prevFrameIdx = (currentFrameIdx + 11) % 12;

  const bgClass = previewBg === "checker" ? "bg-checkerboard" : "";
  const bgColor =
    previewBg === "light" ? "#ffffff" : previewBg === "dark" ? "#111115" : undefined;

  return (
    <div className="flex flex-col h-full" style={{ background: "var(--surface-base)" }}>
      {/* Header Banner clarifying Fixture vs Real Backend */}
      <div
        className="px-4 py-2 border-b flex items-center justify-between flex-wrap gap-2"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold">Animation Studio Spike — Role: busy</span>
          <span
            className="px-2 py-0.5 rounded text-[11px] font-mono-tech border"
            style={{
              background: "var(--status-info-bg)",
              color: "var(--status-info)",
              borderColor: "var(--status-info)",
            }}
          >
            Dữ liệu: Fixture PNG 12-frame (Chưa nối ANI Decoder Backend)
          </span>
        </div>
        <div className="text-xs font-mono-tech" style={{ color: "var(--text-secondary)" }}>
          Continuous t={Math.round(currentTimeMs)}ms / {durationMs}ms · Default 12f @ 100ms (6 jiffies)
        </div>
      </div>

      {/* Main Middle Area */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-3 p-3 overflow-y-auto">
        {/* Left: Static vs Animated Tracks */}
        <div
          className="rounded border p-3 space-y-2.5"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <h3 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
            Layer Animation Tracks
          </h3>
          <div
            className="p-2.5 rounded border flex items-center justify-between"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            <div>
              <div className="text-xs font-medium">Busy Core (Functional)</div>
              <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                Static Layer Lock — Không biến dạng
              </div>
            </div>
            <span
              className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px]"
              style={{ background: "var(--status-locked-bg)", color: "var(--status-locked)" }}
            >
              <Lock size={12} aria-hidden="true" />
              Static Lock
            </span>
          </div>

          <div
            className="p-2.5 rounded border space-y-2"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--accent-primary)" }}
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium">Orbit Sparks (Decorative)</span>
              <span className="text-[11px] font-mono-tech" style={{ color: "var(--accent-primary)" }}>
                {motionParams.preset}
              </span>
            </div>
            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: "var(--text-secondary)" }}>Tốc độ preview ({motionParams.speedMultiplier}×)</span>
              <input
                type="range"
                min={0.25}
                max={2}
                step={0.25}
                value={motionParams.speedMultiplier}
                onChange={(e) => updateMotionParams({ speedMultiplier: Number(e.target.value) })}
                className="cursor-pointer"
              />
            </label>
          </div>
        </div>

        {/* Center: Playback Viewport */}
        <div
          className="rounded border p-3 flex flex-col items-center justify-center gap-3"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <div className="flex items-center gap-6">
            {/* Zoomed 4x */}
            <div className="flex flex-col items-center gap-1">
              <div
                className={`relative border ${bgClass}`}
                style={{ width: 192, height: 192, borderColor: "var(--border-strong)", backgroundColor: bgColor }}
              >
                {onionSkin && (
                  <img
                    src={FIXTURE_FRAMES[prevFrameIdx]}
                    alt=""
                    aria-hidden="true"
                    className="absolute inset-0 w-full h-full pixelated opacity-30"
                  />
                )}
                <img
                  src={FIXTURE_FRAMES[currentFrameIdx]}
                  alt={`Frame ${currentFrameIdx}`}
                  className="relative w-full h-full pixelated"
                />
              </div>
              <span className="text-[11px] font-mono-tech" style={{ color: "var(--text-secondary)" }}>
                4× Zoom ({currentFrameIdx.toString().padStart(2, "0")}/11)
              </span>
            </div>

            {/* 48x48 Actual */}
            <div className="flex flex-col items-center gap-1">
              <div
                className={`border flex items-center justify-center ${bgClass}`}
                style={{ width: 56, height: 56, borderColor: "var(--border-strong)", backgroundColor: bgColor }}
              >
                <img
                  src={FIXTURE_FRAMES[currentFrameIdx]}
                  alt={`Actual 48x48 Frame ${currentFrameIdx}`}
                  width={48}
                  height={48}
                  className="pixelated"
                />
              </div>
              <span className="text-[11px] font-mono-tech" style={{ color: "var(--text-secondary)" }}>
                48×48 CSS
              </span>
            </div>
          </div>
        </div>

        {/* Right: Seam Preview (11 -> 00) */}
        <div
          className="rounded border p-3 space-y-2.5"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <h3 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
            Seam Loop Check (Frame 11 → Frame 00)
          </h3>
          <div className="flex items-center justify-center gap-4 pt-2">
            <div className="flex flex-col items-center gap-1">
              <div
                className={`border ${bgClass}`}
                style={{ width: 96, height: 96, borderColor: "var(--border-strong)", backgroundColor: bgColor }}
              >
                <img src={FIXTURE_FRAMES[11]} alt="Frame 11" className="w-full h-full pixelated" />
              </div>
              <span className="text-[11px] font-mono-tech">Frame 11</span>
            </div>
            <span className="text-xs font-mono-tech" style={{ color: "var(--text-secondary)" }}>→</span>
            <div className="flex flex-col items-center gap-1">
              <div
                className={`border ${bgClass}`}
                style={{ width: 96, height: 96, borderColor: "var(--border-strong)", backgroundColor: bgColor }}
              >
                <img src={FIXTURE_FRAMES[0]} alt="Frame 00" className="w-full h-full pixelated" />
              </div>
              <span className="text-[11px] font-mono-tech">Frame 00</span>
            </div>
          </div>
          <p className="text-[11px]" style={{ color: "var(--text-muted)" }}>
            Kiểm tra điểm nối vòng lặp giữa frame cuối và frame đầu để tránh giật khung hình.
          </p>
        </div>
      </div>

      {/* Bottom Timeline & Frame Strip */}
      <div
        className="border-t p-3 space-y-2.5"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => stepFrame(-1)}
              aria-label="Frame trước"
              className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
              style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
            >
              <CaretLeft size={14} aria-hidden="true" />
            </button>
            <button
              type="button"
              onClick={() => setIsPlaying(!isPlaying)}
              aria-label={isPlaying ? "Tạm dừng animation" : "Phát animation"}
              className="h-7 px-3 inline-flex items-center gap-1.5 rounded text-xs font-medium cursor-pointer"
              style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
            >
              {isPlaying ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
              <span>{isPlaying ? "Tạm dừng" : "Phát"}</span>
            </button>
            <button
              type="button"
              onClick={() => stepFrame(1)}
              aria-label="Frame tiếp theo"
              className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
              style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
            >
              <CaretRight size={14} aria-hidden="true" />
            </button>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              aria-pressed={loop}
              onClick={() => toggleAnimationFlag("loop")}
              className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
              style={{
                borderColor: loop ? "var(--accent-primary)" : "var(--border-subtle)",
                background: loop ? "var(--accent-subtle)" : "var(--surface-elevated)",
              }}
            >
              <ArrowsClockwise size={13} aria-hidden="true" />
              <span>Loop</span>
            </button>
            <button
              type="button"
              aria-pressed={onionSkin}
              onClick={() => toggleAnimationFlag("onionSkin")}
              className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
              style={{
                borderColor: onionSkin ? "var(--accent-primary)" : "var(--border-subtle)",
                background: onionSkin ? "var(--accent-subtle)" : "var(--surface-elevated)",
              }}
            >
              <Stack size={13} aria-hidden="true" />
              <span>Onion Skin</span>
            </button>
          </div>
        </div>

        {/* 12-Frame Strip */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          {FIXTURE_FRAMES.map((src, idx) => {
            const active = idx === currentFrameIdx;
            return (
              <button
                key={idx}
                type="button"
                onClick={() => {
                  setIsPlaying(false);
                  setCurrentTimeMs(idx * frameDurationMs);
                }}
                aria-label={`Chọn frame ${idx}`}
                aria-pressed={active}
                className="flex flex-col items-center p-1 rounded border shrink-0 cursor-pointer"
                style={{
                  borderColor: active ? "var(--accent-primary)" : "var(--border-subtle)",
                  background: active ? "var(--accent-subtle)" : "var(--surface-elevated)",
                }}
              >
                <div className={`w-10 h-10 ${bgClass}`} style={{ backgroundColor: bgColor }}>
                  <img src={src} alt="" aria-hidden="true" className="w-full h-full pixelated" />
                </div>
                <span className="text-[10px] font-mono-tech mt-0.5">
                  {String(idx).padStart(2, "0")}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
