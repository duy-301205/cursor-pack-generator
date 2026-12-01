import * as Tabs from "@radix-ui/react-tabs";
import {
  ArrowDown,
  ArrowUp,
  Eye,
  EyeSlash,
  Lock,
  LockOpen,
} from "@phosphor-icons/react";
import { useStudioStore } from "../store/studioStore";

export function RoleInspectorPanel() {
  const {
    roles,
    selectedRoleId,
    selectedLayerId,
    selectLayer,
    updateLayer,
    moveLayerOrder,
    setHotspot,
  } = useStudioStore();

  const role = roles.find((r) => r.id === selectedRoleId) ?? roles[0];
  if (!role) return null;

  const isRoleLocked = role.status.lock === "locked";
  const selectedLayer = role.layers.find((l) => l.id === selectedLayerId) ?? null;

  return (
    <div className="flex flex-col h-full" style={{ background: "var(--surface-panel)" }}>
      <Tabs.Root defaultValue="layers" className="flex flex-col h-full">
        <Tabs.List
          className="flex border-b px-2 pt-1.5 gap-1"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          <Tabs.Trigger
            value="layers"
            className="px-2.5 py-1.5 text-xs font-medium rounded-t cursor-pointer data-[state=active]:border-b-2"
            style={{ borderColor: "var(--accent-primary)" }}
          >
            Layers ({role.layers.length})
          </Tabs.Trigger>
          <Tabs.Trigger
            value="properties"
            className="px-2.5 py-1.5 text-xs font-medium rounded-t cursor-pointer data-[state=active]:border-b-2"
            style={{ borderColor: "var(--accent-primary)" }}
          >
            Thuộc tính & Hotspot
          </Tabs.Trigger>
        </Tabs.List>

        {isRoleLocked && (
          <div
            className="mx-2.5 mt-2 px-2.5 py-1.5 rounded text-xs flex items-center gap-1.5 border"
            style={{
              background: "var(--status-locked-bg)",
              color: "var(--status-locked)",
              borderColor: "var(--status-locked)",
            }}
          >
            <Lock size={14} aria-hidden="true" />
            <span>Role đang khóa ({role.status.lockReason ?? "Protected"}). Mở khóa để sửa.</span>
          </div>
        )}

        <Tabs.Content value="layers" className="flex-1 overflow-y-auto p-2.5 space-y-1.5">
          {/* Render top-most layer first */}
          {[...role.layers].reverse().map((layer, revIdx) => {
            const actualIdx = role.layers.length - 1 - revIdx;
            const isSelected = layer.id === selectedLayerId;

            return (
              <div
                key={layer.id}
                className="p-2 rounded border flex flex-col gap-1.5"
                style={{
                  background: isSelected ? "var(--accent-subtle)" : "var(--surface-elevated)",
                  borderColor: isSelected ? "var(--accent-primary)" : "var(--border-subtle)",
                }}
              >
                <div className="flex items-center justify-between gap-1.5">
                  <button
                    type="button"
                    onClick={() => selectLayer(layer.id)}
                    className="flex-1 text-left text-xs font-medium truncate cursor-pointer"
                  >
                    {layer.name}
                  </button>

                  <div className="flex items-center gap-0.5">
                    <button
                      type="button"
                      disabled={isRoleLocked || actualIdx === role.layers.length - 1}
                      onClick={() => moveLayerOrder(role.id, layer.id, "up")}
                      aria-label={`Đưa layer ${layer.name} lên trên`}
                      title="Đưa lên trên"
                      className="h-6 w-6 inline-flex items-center justify-center rounded hover:opacity-80 disabled:opacity-35 cursor-pointer"
                    >
                      <ArrowUp size={13} aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      disabled={isRoleLocked || actualIdx === 0}
                      onClick={() => moveLayerOrder(role.id, layer.id, "down")}
                      aria-label={`Đưa layer ${layer.name} xuống dưới`}
                      title="Đưa xuống dưới"
                      className="h-6 w-6 inline-flex items-center justify-center rounded hover:opacity-80 disabled:opacity-35 cursor-pointer"
                    >
                      <ArrowDown size={13} aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      disabled={isRoleLocked}
                      aria-pressed={layer.visible}
                      aria-label={layer.visible ? `Ẩn layer ${layer.name}` : `Hiện layer ${layer.name}`}
                      onClick={() => updateLayer(role.id, layer.id, { visible: !layer.visible })}
                      className="h-6 w-6 inline-flex items-center justify-center rounded disabled:opacity-35 cursor-pointer"
                    >
                      {layer.visible ? <Eye size={13} aria-hidden="true" /> : <EyeSlash size={13} aria-hidden="true" />}
                    </button>
                    <button
                      type="button"
                      disabled={isRoleLocked}
                      aria-pressed={layer.locked}
                      aria-label={layer.locked ? `Mở khóa layer ${layer.name}` : `Khóa layer ${layer.name}`}
                      onClick={() => updateLayer(role.id, layer.id, { locked: !layer.locked })}
                      className="h-6 w-6 inline-flex items-center justify-center rounded disabled:opacity-35 cursor-pointer"
                    >
                      {layer.locked ? (
                        <Lock size={13} style={{ color: "var(--status-locked)" }} aria-hidden="true" />
                      ) : (
                        <LockOpen size={13} aria-hidden="true" />
                      )}
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between text-[11px]" style={{ color: "var(--text-secondary)" }}>
                  <span className="font-mono-tech uppercase text-[10px]">
                    {layer.semanticTag === "functional" ? "Functional" : "Decorative"}
                  </span>
                  <span className="font-mono-tech">
                    ({layer.x}, {layer.y}) · {Math.round(layer.opacity * 100)}%
                  </span>
                </div>
              </div>
            );
          })}
        </Tabs.Content>

        <Tabs.Content value="properties" className="flex-1 overflow-y-auto p-3 space-y-4">
          {/* Hotspot Editor */}
          <section className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
              Hotspot (0..47)
            </h3>
            <div className="grid grid-cols-2 gap-2">
              <label className="flex flex-col gap-1 text-xs">
                <span style={{ color: "var(--text-secondary)" }}>Hotspot X</span>
                <input
                  type="number"
                  min={0}
                  max={47}
                  disabled={isRoleLocked}
                  value={role.hotspot.x}
                  onChange={(e) => setHotspot(role.id, { ...role.hotspot, x: Number(e.target.value) })}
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
                  disabled={isRoleLocked}
                  value={role.hotspot.y}
                  onChange={(e) => setHotspot(role.id, { ...role.hotspot, y: Number(e.target.value) })}
                  className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                />
              </label>
            </div>
            <div className="flex gap-1.5">
              <button
                type="button"
                disabled={isRoleLocked}
                onClick={() => setHotspot(role.id, { x: 6, y: 4 })}
                className="px-2 py-1 rounded border text-[11px] cursor-pointer disabled:opacity-45"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
              >
                Tip (6,4)
              </button>
              <button
                type="button"
                disabled={isRoleLocked}
                onClick={() => setHotspot(role.id, { x: 24, y: 24 })}
                className="px-2 py-1 rounded border text-[11px] cursor-pointer disabled:opacity-45"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
              >
                Center (24,24)
              </button>
            </div>
          </section>

          {/* Selected Layer Transform */}
          <section className="space-y-2 border-t pt-3" style={{ borderColor: "var(--border-subtle)" }}>
            <h3 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
              Layer Transform
            </h3>
            {!selectedLayer ? (
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                Chọn một layer để chỉnh tọa độ và độ mờ.
              </p>
            ) : (
              <div className="space-y-2.5">
                <div className="text-xs font-medium truncate">{selectedLayer.name}</div>
                <div className="grid grid-cols-2 gap-2">
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>X (px)</span>
                    <input
                      type="number"
                      disabled={isRoleLocked || selectedLayer.locked}
                      value={selectedLayer.x}
                      onChange={(e) =>
                        updateLayer(role.id, selectedLayer.id, { x: Math.round(Number(e.target.value)) })
                      }
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Y (px)</span>
                    <input
                      type="number"
                      disabled={isRoleLocked || selectedLayer.locked}
                      value={selectedLayer.y}
                      onChange={(e) =>
                        updateLayer(role.id, selectedLayer.id, { y: Math.round(Number(e.target.value)) })
                      }
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Scale</span>
                    <input
                      type="number"
                      step={0.1}
                      min={0.2}
                      max={3}
                      disabled={isRoleLocked || selectedLayer.locked}
                      value={selectedLayer.scaleX}
                      onChange={(e) => {
                        const v = Number(e.target.value);
                        updateLayer(role.id, selectedLayer.id, { scaleX: v, scaleY: v });
                      }}
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                  <label className="flex flex-col gap-1 text-xs">
                    <span style={{ color: "var(--text-secondary)" }}>Xoay (deg)</span>
                    <input
                      type="number"
                      disabled={isRoleLocked || selectedLayer.locked}
                      value={selectedLayer.rotation}
                      onChange={(e) =>
                        updateLayer(role.id, selectedLayer.id, { rotation: Number(e.target.value) })
                      }
                      className="h-7 px-2 rounded border font-mono-tech text-xs disabled:opacity-45"
                      style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                    />
                  </label>
                </div>

                <label className="flex flex-col gap-1 text-xs">
                  <div className="flex justify-between">
                    <span style={{ color: "var(--text-secondary)" }}>Opacity</span>
                    <span className="font-mono-tech">{Math.round(selectedLayer.opacity * 100)}%</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    disabled={isRoleLocked || selectedLayer.locked}
                    value={selectedLayer.opacity}
                    onChange={(e) =>
                      updateLayer(role.id, selectedLayer.id, { opacity: Number(e.target.value) })
                    }
                    className="w-full cursor-pointer disabled:opacity-45"
                  />
                </label>
              </div>
            )}
          </section>
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
