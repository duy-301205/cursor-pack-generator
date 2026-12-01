import { useEffect, useRef, useState } from "react";
import { useAuthBlobUrl } from "../api/hooks";
import type { PreviewBackground } from "../app/store/workspaceStore";

export function ActualSizePreview({
  artifactUrl,
  previewBg,
  label = "Artifact Backend thật",
  cacheBust,
}: {
  artifactUrl: string | null | undefined;
  previewBg: PreviewBackground;
  label?: string;
  cacheBust?: string | number;
}) {
  const { blobUrl } = useAuthBlobUrl(artifactUrl, cacheBust);
  const physicalCanvasRef = useRef<HTMLCanvasElement>(null);
  const scaledCanvasRef = useRef<HTMLCanvasElement>(null);
  const [dpr, setDpr] = useState(() => window.devicePixelRatio || 1);

  useEffect(() => {
    const updateDpr = () => setDpr(window.devicePixelRatio || 1);
    window.addEventListener("resize", updateDpr);
    return () => window.removeEventListener("resize", updateDpr);
  }, []);

  useEffect(() => {
    if (!blobUrl) {
      for (const target of [physicalCanvasRef.current, scaledCanvasRef.current]) {
        const ctx = target?.getContext("2d");
        ctx?.clearRect(0, 0, 48, 48);
      }
      return;
    }
    let cancelled = false;
    const img = new window.Image();
    img.onload = () => {
      if (cancelled) return;
      for (const target of [physicalCanvasRef.current, scaledCanvasRef.current]) {
        const ctx = target?.getContext("2d");
        if (ctx) {
          ctx.imageSmoothingEnabled = false;
          ctx.clearRect(0, 0, 48, 48);
          ctx.drawImage(img, 0, 0, 48, 48);
        }
      }
    };
    img.src = blobUrl;
    return () => {
      cancelled = true;
    };
  }, [blobUrl]);

  const bgClass = previewBg === "checker" ? "bg-checkerboard" : "";
  const bgColor =
    previewBg === "light" ? "#ffffff" : previewBg === "dark" ? "#111115" : undefined;
  const physicalCssSize = 48 / dpr;
  const dpiPercent = Math.round(dpr * 100);

  return (
    <div
      className="p-2.5 border-t flex flex-col gap-2"
      style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
    >
      <div className="flex items-center justify-between text-[11px]">
        <span className="font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          Actual 48×48 ({label})
        </span>
        <span className="font-mono-tech" style={{ color: "var(--text-muted)" }}>
          DPR: {dpr.toFixed(2)} ({dpiPercent}%)
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2.5">
        <div
          className="p-2 rounded border flex items-center gap-2.5"
          style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
        >
          <div
            className={`flex items-center justify-center border shrink-0 ${bgClass}`}
            style={{
              width: 54,
              height: 54,
              borderColor: "var(--border-strong)",
              backgroundColor: bgColor,
            }}
          >
            <canvas
              ref={physicalCanvasRef}
              width={48}
              height={48}
              className="pixelated"
              style={{ width: `${physicalCssSize}px`, height: `${physicalCssSize}px` }}
            />
          </div>
          <div className="min-w-0">
            <div className="text-xs font-medium">1:1 Physical Pixel</div>
            <div className="text-[11px] font-mono-tech" style={{ color: "var(--text-secondary)" }}>
              {physicalCssSize.toFixed(1)}×{physicalCssSize.toFixed(1)} CSS px
            </div>
            <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>
              48×48 điểm ảnh vật lý
            </div>
          </div>
        </div>

        <div
          className="p-2 rounded border flex items-center gap-2.5"
          style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
        >
          <div
            className={`flex items-center justify-center border shrink-0 ${bgClass}`}
            style={{
              width: 54,
              height: 54,
              borderColor: "var(--border-strong)",
              backgroundColor: bgColor,
            }}
          >
            <canvas
              ref={scaledCanvasRef}
              width={48}
              height={48}
              className="pixelated"
              style={{ width: "48px", height: "48px" }}
            />
          </div>
          <div className="min-w-0">
            <div className="text-xs font-medium">CSS 48px (DPI Scaled)</div>
            <div className="text-[11px] font-mono-tech" style={{ color: "var(--text-secondary)" }}>
              {Math.round(48 * dpr)}×{Math.round(48 * dpr)} physical px
            </div>
            <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>
              {dpiPercent === 100
                ? "Khớp 100% DPI"
                : `Phóng ${dpiPercent}% (chưa phải cursor Windows thật)`}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
