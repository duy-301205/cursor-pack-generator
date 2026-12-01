import { useEffect, useRef, useState } from "react";
import { Stage, Layer, Image as KonvaImage, Rect, Line, Group, Transformer } from "react-konva";
import type Konva from "konva";
import {
  Crosshair,
  Eye,
  GridFour,
  HandGrabbing,
  MagnifyingGlassMinus,
  MagnifyingGlassPlus,
  Selection,
  SquareHalf,
  UploadSimple,
} from "@phosphor-icons/react";
import { useStudioStore } from "../store/studioStore";
import type { CanvasLayer } from "../types/studio";

function useLoadedImage(src: string): HTMLImageElement | null {
  const [img, setImg] = useState<HTMLImageElement | null>(null);
  useEffect(() => {
    let mounted = true;
    const image = new window.Image();
    image.crossOrigin = "anonymous";
    image.onload = () => {
      if (mounted) setImg(image);
    };
    image.src = src;
    return () => {
      mounted = false;
    };
  }, [src]);
  return img;
}

function LayerNode({
  layer,
  zoom,
  isSelected,
  roleLocked,
  showMaskOverlay,
  onSelect,
  onChange,
}: {
  layer: CanvasLayer;
  zoom: number;
  isSelected: boolean;
  roleLocked: boolean;
  showMaskOverlay: boolean;
  onSelect: () => void;
  onChange: (patch: Partial<CanvasLayer>) => void;
}) {
  const img = useLoadedImage(layer.src);
  const shapeRef = useRef<Konva.Image>(null);
  const trRef = useRef<Konva.Transformer>(null);

  const canEdit = !roleLocked && !layer.locked;

  useEffect(() => {
    if (isSelected && canEdit && trRef.current && shapeRef.current) {
      trRef.current.nodes([shapeRef.current]);
      trRef.current.getLayer()?.batchDraw();
    }
  }, [isSelected, canEdit, zoom, layer]);

  if (!layer.visible || !img) return null;

  return (
    <>
      <KonvaImage
        ref={shapeRef}
        image={img}
        x={layer.x * zoom}
        y={layer.y * zoom}
        width={48 * zoom}
        height={48 * zoom}
        scaleX={layer.scaleX}
        scaleY={layer.scaleY}
        rotation={layer.rotation}
        opacity={layer.opacity}
        draggable={canEdit}
        onClick={(e) => {
          e.cancelBubble = true;
          onSelect();
        }}
        onDragEnd={(e) => {
          onChange({
            x: Math.round(e.target.x() / zoom),
            y: Math.round(e.target.y() / zoom),
          });
        }}
        onTransformEnd={() => {
          const node = shapeRef.current;
          if (!node) return;
          onChange({
            x: Math.round(node.x() / zoom),
            y: Math.round(node.y() / zoom),
            scaleX: Number(node.scaleX().toFixed(2)),
            scaleY: Number(node.scaleY().toFixed(2)),
            rotation: Math.round(node.rotation()),
          });
        }}
      />
      {showMaskOverlay && (
        <Rect
          x={layer.x * zoom}
          y={layer.y * zoom}
          width={48 * zoom * layer.scaleX}
          height={48 * zoom * layer.scaleY}
          fill={
            layer.semanticTag === "functional"
              ? "rgba(34, 197, 94, 0.14)"
              : "rgba(56, 189, 248, 0.14)"
          }
          stroke={layer.semanticTag === "functional" ? "#22c55e" : "#38bdf8"}
          strokeWidth={1}
          listening={false}
        />
      )}
      {isSelected && canEdit && (
        <Transformer
          ref={trRef}
          rotateEnabled
          keepRatio={false}
          borderStroke="#3b82f6"
          anchorStroke="#3b82f6"
          anchorFill="#ffffff"
          anchorSize={7}
        />
      )}
    </>
  );
}

export function CanvasEditor() {
  const {
    roles,
    selectedRoleId,
    selectedLayerId,
    zoom,
    panX,
    panY,
    showGrid,
    showSafeArea,
    showHotspot,
    showMaskOverlay,
    editingHotspot,
    previewBg,
    setZoom,
    setPan,
    setPreviewBg,
    toggleOverlay,
    selectLayer,
    updateLayer,
    addImportedLayer,
    setHotspot,
  } = useStudioStore();

  const role = roles.find((r) => r.id === selectedRoleId) ?? roles[0];
  const containerRef = useRef<HTMLDivElement>(null);
  const stageRef = useRef<Konva.Stage>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [stageSize, setStageSize] = useState({ width: 520, height: 420 });
  const [spacePanning, setSpacePanning] = useState(false);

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
      if (e.code === "Space") setSpacePanning(true);
    };
    const onKeyUp = (e: KeyboardEvent) => {
      if (e.code === "Space") setSpacePanning(false);
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
    };
  }, []);

  // Ensure crisp nearest-neighbor rendering on Konva canvas
  useEffect(() => {
    const stage = stageRef.current;
    if (!stage) return;
    for (const layer of stage.getLayers()) {
      const ctx = layer.getContext()._context as CanvasRenderingContext2D | undefined;
      if (ctx) ctx.imageSmoothingEnabled = false;
    }
  });

  if (!role) return null;

  const canvasPx = 48 * zoom;
  const originX = Math.floor((stageSize.width - canvasPx) / 2) + panX;
  const originY = Math.floor((stageSize.height - canvasPx) / 2) + panY;
  const isRoleLocked = role.status.lock === "locked";

  const handleImportPng = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    addImportedLayer(role.id, file.name, url);
    e.target.value = "";
  };

  return (
    <div className="flex flex-col h-full" style={{ background: "var(--surface-canvas-bg)" }}>
      {/* Canvas Toolbar */}
      <div
        className="flex items-center justify-between gap-2 px-3 py-1.5 border-b flex-wrap"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setZoom(zoom - 2)}
            aria-label="Thu nhỏ canvas"
            title="Thu nhỏ ([)"
            className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
            style={{ borderColor: "var(--border-subtle)", background: "var(--surface-elevated)" }}
          >
            <MagnifyingGlassMinus size={15} aria-hidden="true" />
          </button>
          <span className="font-mono-tech text-xs px-1.5 min-w-[44px] text-center">
            {zoom}×
          </span>
          <button
            type="button"
            onClick={() => setZoom(zoom + 2)}
            aria-label="Phóng to canvas"
            title="Phóng to (])"
            className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
            style={{ borderColor: "var(--border-subtle)", background: "var(--surface-elevated)" }}
          >
            <MagnifyingGlassPlus size={15} aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => setPan(0, 0)}
            aria-label="Căn giữa canvas"
            title="Căn giữa canvas"
            className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer ml-1"
            style={{ borderColor: "var(--border-subtle)", background: "var(--surface-elevated)" }}
          >
            <HandGrabbing size={14} aria-hidden="true" />
            <span>Reset Pan</span>
          </button>
        </div>

        {/* Overlays */}
        <div className="flex items-center gap-1">
          <button
            type="button"
            aria-pressed={showGrid}
            onClick={() => toggleOverlay("showGrid")}
            className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{
              borderColor: showGrid ? "var(--accent-primary)" : "var(--border-subtle)",
              background: showGrid ? "var(--accent-subtle)" : "var(--surface-elevated)",
            }}
          >
            <GridFour size={14} aria-hidden="true" />
            <span>Grid</span>
          </button>
          <button
            type="button"
            aria-pressed={showSafeArea}
            onClick={() => toggleOverlay("showSafeArea")}
            className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{
              borderColor: showSafeArea ? "var(--accent-primary)" : "var(--border-subtle)",
              background: showSafeArea ? "var(--accent-subtle)" : "var(--surface-elevated)",
            }}
          >
            <Selection size={14} aria-hidden="true" />
            <span>Safe 40px</span>
          </button>
          <button
            type="button"
            aria-pressed={showHotspot}
            onClick={() => toggleOverlay("showHotspot")}
            className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{
              borderColor: showHotspot ? "var(--accent-primary)" : "var(--border-subtle)",
              background: showHotspot ? "var(--accent-subtle)" : "var(--surface-elevated)",
            }}
          >
            <Crosshair size={14} aria-hidden="true" />
            <span>Hotspot</span>
          </button>
          <button
            type="button"
            aria-pressed={showMaskOverlay}
            onClick={() => toggleOverlay("showMaskOverlay")}
            className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer"
            style={{
              borderColor: showMaskOverlay ? "var(--accent-primary)" : "var(--border-subtle)",
              background: showMaskOverlay ? "var(--accent-subtle)" : "var(--surface-elevated)",
            }}
          >
            <Eye size={14} aria-hidden="true" />
            <span>Mask</span>
          </button>
          <button
            type="button"
            aria-pressed={editingHotspot}
            disabled={isRoleLocked}
            onClick={() => toggleOverlay("editingHotspot")}
            title="Click lên canvas để đặt Hotspot"
            className="h-7 px-2 inline-flex items-center gap-1 rounded border text-xs cursor-pointer disabled:opacity-45"
            style={{
              borderColor: editingHotspot ? "var(--overlay-hotspot)" : "var(--border-subtle)",
              background: editingHotspot ? "var(--status-error-bg)" : "var(--surface-elevated)",
            }}
          >
            <Crosshair size={14} aria-hidden="true" />
            <span>Đặt Hotspot</span>
          </button>
        </div>

        {/* Background & Import PNG */}
        <div className="flex items-center gap-1">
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
                <SquareHalf size={12} aria-hidden="true" />
                <span>{bg === "checker" ? "Caro" : bg === "light" ? "Sáng" : "Tối"}</span>
              </button>
            ))}
          </div>

          <input
            ref={fileInputRef}
            type="file"
            accept="image/png"
            onChange={handleImportPng}
            className="hidden"
          />
          <button
            type="button"
            disabled={isRoleLocked}
            onClick={() => fileInputRef.current?.click()}
            className="h-7 px-2.5 inline-flex items-center gap-1 rounded text-xs font-medium cursor-pointer disabled:opacity-45 ml-1"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <UploadSimple size={14} aria-hidden="true" />
            <span>Import PNG</span>
          </button>
        </div>
      </div>

      {/* Main Canvas Stage */}
      <div
        ref={containerRef}
        className="relative flex-1 overflow-hidden select-none"
        style={{ cursor: spacePanning ? "grab" : editingHotspot ? "crosshair" : "default" }}
      >
        {/* Background behind 48x48 canvas */}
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
          draggable={spacePanning}
          onDragEnd={(e) => {
            if (spacePanning) {
              setPan(panX + Math.round(e.target.x()), panY + Math.round(e.target.y()));
              e.target.position({ x: 0, y: 0 });
            }
          }}
          onMouseDown={(e) => {
            if (editingHotspot && !isRoleLocked) {
              const pos = e.target.getStage()?.getPointerPosition();
              if (pos) {
                const hx = Math.floor((pos.x - originX) / zoom);
                const hy = Math.floor((pos.y - originY) / zoom);
                setHotspot(role.id, { x: hx, y: hy });
                toggleOverlay("editingHotspot");
              }
              return;
            }
            if (e.target === e.target.getStage()) {
              selectLayer(null);
            }
          }}
        >
          <Layer>
            <Group x={originX} y={originY}>
              {role.layers.map((layer) => (
                <LayerNode
                  key={layer.id}
                  layer={layer}
                  zoom={zoom}
                  isSelected={layer.id === selectedLayerId}
                  roleLocked={isRoleLocked}
                  showMaskOverlay={showMaskOverlay}
                  onSelect={() => selectLayer(layer.id)}
                  onChange={(patch) => updateLayer(role.id, layer.id, patch)}
                />
              ))}

              {/* Pixel Grid */}
              {showGrid && zoom >= 4 && (
                <Group listening={false}>
                  {Array.from({ length: 47 }, (_, idx) => {
                    const pos = (idx + 1) * zoom;
                    return (
                      <Group key={idx}>
                        <Line
                          points={[pos, 0, pos, canvasPx]}
                          stroke="rgba(148,163,184,0.22)"
                          strokeWidth={1}
                        />
                        <Line
                          points={[0, pos, canvasPx, pos]}
                          stroke="rgba(148,163,184,0.22)"
                          strokeWidth={1}
                        />
                      </Group>
                    );
                  })}
                </Group>
              )}

              {/* Safe Area 40x40 (4px padding) */}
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

              {/* Hotspot Crosshair */}
              {showHotspot && (
                <Group listening={false}>
                  <Line
                    points={[
                      (role.hotspot.x + 0.5) * zoom,
                      0,
                      (role.hotspot.x + 0.5) * zoom,
                      canvasPx,
                    ]}
                    stroke="#f43f5e"
                    strokeWidth={1}
                    opacity={0.75}
                  />
                  <Line
                    points={[
                      0,
                      (role.hotspot.y + 0.5) * zoom,
                      canvasPx,
                      (role.hotspot.y + 0.5) * zoom,
                    ]}
                    stroke="#f43f5e"
                    strokeWidth={1}
                    opacity={0.75}
                  />
                  <Rect
                    x={role.hotspot.x * zoom}
                    y={role.hotspot.y * zoom}
                    width={zoom}
                    height={zoom}
                    stroke="#f43f5e"
                    strokeWidth={1.5}
                  />
                </Group>
              )}
            </Group>
          </Layer>
        </Stage>

        {/* Bottom HUD */}
        <div
          className="absolute bottom-2 left-2 right-2 flex items-center justify-between px-2.5 py-1 rounded text-[11px] font-mono-tech pointer-events-none"
          style={{ background: "rgba(20, 20, 23, 0.85)", color: "#fafafa", border: "1px solid var(--border-subtle)" }}
        >
          <span>
            Role: <strong>{role.id}</strong> | Canvas: 48×48px | Hotspot: ({role.hotspot.x},{" "}
            {role.hotspot.y})
          </span>
          <span>
            Nguồn:{" "}
            {role.dataSource === "user_import" ? "PNG Import Thật" : "Fixture 48×48 PNG"} | Space+Kéo để Pan
          </span>
        </div>
      </div>
    </div>
  );
}
