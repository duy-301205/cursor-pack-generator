import { useEffect, useRef, useState } from "react";
import { useStudioStore } from "../store/studioStore";

export function ActualSizePreview() {
  const { roles, selectedRoleId, previewBg } = useStudioStore();
  const role = roles.find((r) => r.id === selectedRoleId) ?? roles[0];

  const physicalCanvasRef = useRef<HTMLCanvasElement>(null);
  const scaledCanvasRef = useRef<HTMLCanvasElement>(null);
  const [dpr, setDpr] = useState(() => window.devicePixelRatio || 1);

  useEffect(() => {
    const updateDpr = () => setDpr(window.devicePixelRatio || 1);
    window.addEventListener("resize", updateDpr);
    return () => window.removeEventListener("resize", updateDpr);
  }, []);

  // Composite real visible layers into 48x48 offscreen & paint both previews
  useEffect(() => {
    if (!role) return;
    let cancelled = false;

    const loadAll = async () => {
      const offscreen = document.createElement("canvas");
      offscreen.width = 48;
      offscreen.height = 48;
      const ctx = offscreen.getContext("2d");
      if (!ctx) return;
      ctx.imageSmoothingEnabled = false;
      ctx.clearRect(0, 0, 48, 48);

      for (const layer of role.layers) {
        if (!layer.visible) continue;
        const img = await new Promise<HTMLImageElement | null>((resolve) => {
          const im = new window.Image();
          im.crossOrigin = "anonymous";
          im.onload = () => resolve(im);
          im.onerror = () => resolve(null);
          im.src = layer.src;
        });
        if (cancelled || !img) continue;
        ctx.save();
        ctx.globalAlpha = layer.opacity;
        ctx.translate(layer.x, layer.y);
        ctx.rotate((layer.rotation * Math.PI) / 180);
        ctx.scale(layer.scaleX, layer.scaleY);
        ctx.drawImage(img, 0, 0, 48, 48);
        ctx.restore();
      }

      if (cancelled) return;
      for (const target of [physicalCanvasRef.current, scaledCanvasRef.current]) {
        const tctx = target?.getContext("2d");
        if (tctx) {
          tctx.imageSmoothingEnabled = false;
          tctx.clearRect(0, 0, 48, 48);
          tctx.drawImage(offscreen, 0, 0);
        }
      }
    };

    loadAll();
    return () => {
      cancelled = true;
    };
  }, [role]);

  if (!role) return null;

  const bgClass = previewBg === "checker" ? "bg-checkerboard" : "";
  const bgColor =
    previewBg === "light" ? "#ffffff" : previewBg === "dark" ? "#111115" : undefined;

  const physicalCssSize = 48 / dpr;
  const dpiPercent = Math.round(dpr * 100);

  return (
    <div
      className="p-3 border-t flex flex-col gap-2.5"
      style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
    >
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          Kiểm tra kích thước thật 48×48 & Windows DPI
        </span>
        <span className="font-mono-tech text-[11px]" style={{ color: "var(--text-muted)" }}>
          DPR: {dpr.toFixed(2)} ({dpiPercent}%)
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3">
        {/* 1:1 Physical Pixel */}
        <div
          className="p-2.5 rounded border flex items-center gap-3"
          style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
        >
          <div
            className={`flex items-center justify-center border shrink-0 ${bgClass}`}
            style={{
              width: 56,
              height: 56,
              borderColor: "var(--border-strong)",
              backgroundColor: bgColor,
            }}
          >
            <canvas
              ref={physicalCanvasRef}
              width={48}
              height={48}
              className="pixelated"
              style={{
                width: `${physicalCssSize}px`,
                height: `${physicalCssSize}px`,
              }}
            />
          </div>
          <div className="min-w-0">
            <div className="text-xs font-medium">1:1 Physical Pixel</div>
            <div className="text-[11px] font-mono-tech" style={{ color: "var(--text-secondary)" }}>
              {physicalCssSize.toFixed(1)}×{physicalCssSize.toFixed(1)} CSS px
            </div>
            <div className="text-[10px]" style={{ color: "var(--text-muted)" }}>
              Khớp 48×48 điểm ảnh vật lý
            </div>
          </div>
        </div>

        {/* CSS-Scaled (Windows DPI Scaled) */}
        <div
          className="p-2.5 rounded border flex items-center gap-3"
          style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
        >
          <div
            className={`flex items-center justify-center border shrink-0 ${bgClass}`}
            style={{
              width: 56,
              height: 56,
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
                ? "Khớp 100% DPI chuẩn"
                : `Phóng ${dpiPercent}% (chưa phải cursor Windows thật)`}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
