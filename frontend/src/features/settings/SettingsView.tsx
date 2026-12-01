import { useQuery } from "@tanstack/react-query";
import { apiRequest, getRuntimeConfig } from "../../api/client";
import { useCapabilities, useHealth, useReady } from "../../api/hooks";
import { useWorkspaceStore } from "../../app/store/workspaceStore";

export function SettingsView() {
  const { theme, toggleTheme, setConnectionModalOpen } = useWorkspaceStore();
  const health = useHealth();
  const ready = useReady();
  const capabilities = useCapabilities();
  const integrity = useQuery({
    queryKey: ["workspace-integrity"],
    queryFn: () => apiRequest<Record<string, unknown>>("/api/v1/workspace/integrity"),
    enabled: Boolean(getRuntimeConfig().token),
  });

  return (
    <div className="h-full p-4 overflow-y-auto max-w-3xl space-y-4">
      <h1 className="text-base font-semibold">Cài đặt & Trạng thái Runtime</h1>

      <section className="p-3 rounded-lg border space-y-2" style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}>
        <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          Giao diện
        </h2>
        <div className="flex items-center justify-between text-xs">
          <span>Chủ đề (Theme)</span>
          <button
            type="button"
            onClick={toggleTheme}
            className="h-7 px-3 rounded border cursor-pointer"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            {theme === "dark" ? "Dark Charcoal (Đang bật)" : "Light Studio (Đang bật)"}
          </button>
        </div>
      </section>

      <section className="p-3 rounded-lg border space-y-2 text-xs" style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}>
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
            Backend & Engine
          </h2>
          <button
            type="button"
            onClick={() => setConnectionModalOpen(true)}
            className="h-7 px-2.5 rounded border cursor-pointer"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            Cấu hình Token / URL
          </button>
        </div>
        <div className="font-mono-tech space-y-1">
          <div>URL: {getRuntimeConfig().baseUrl}</div>
          <div>API Version: {health.data?.api_version ?? "-"}</div>
          <div>Engine Version: {health.data?.engine_version ?? "-"}</div>
          <div>SQLite Schema: {ready.data?.schema_version ?? "-"}</div>
          <div>Description Semantics: {capabilities.data?.description_semantics ?? "-"}</div>
        </div>
        {integrity.data && (
          <pre className="p-2 rounded border font-mono-tech text-[11px] overflow-auto max-h-40" style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}>
            {JSON.stringify(integrity.data, null, 2)}
          </pre>
        )}
      </section>
    </div>
  );
}
