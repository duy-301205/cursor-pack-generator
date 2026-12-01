import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle, DownloadSimple, Export, XCircle } from "@phosphor-icons/react";
import { apiRequest, fetchAuthenticatedBlob, formatApiErrorVi, newIdempotencyKey } from "../../api/client";
import type { Schemas } from "../../api/api.generated";
import { useWorkspaceStore } from "../../app/store/workspaceStore";

type ExportScope = NonNullable<Schemas["Export"]["scope"]>;

export function ExportCenter() {
  const { activeProjectId, selectedRoleId, setActiveJobId, pushNotice } = useWorkspaceStore();
  const [scope, setScope] = useState<ExportScope>("full");
  const [preflight, setPreflight] = useState<Record<string, unknown> | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  const qcListQuery = useQuery({
    queryKey: ["qc-list", activeProjectId],
    queryFn: () =>
      apiRequest<{ items?: Array<Schemas["ReportView"]> } | Array<Schemas["ReportView"]>>(
        `/api/v1/projects/${activeProjectId}/qc`
      ),
    enabled: Boolean(activeProjectId),
  });

  const qcReports = Array.isArray(qcListQuery.data)
    ? qcListQuery.data
    : (qcListQuery.data?.items ?? []);
  const latestQcReport = qcReports[0] ?? null;

  const exportsQuery = useQuery({
    queryKey: ["exports", activeProjectId],
    queryFn: () =>
      apiRequest<{ items?: Array<Schemas["ExportView"]> } | Array<Schemas["ExportView"]>>(
        `/api/v1/projects/${activeProjectId}/exports`
      ),
    enabled: Boolean(activeProjectId),
  });

  if (!activeProjectId) {
    return (
      <div className="h-full flex items-center justify-center p-6 text-xs" style={{ color: "var(--text-secondary)" }}>
        Hãy mở một project trong &ldquo;Dự án&rdquo; để vào Export Center.
      </div>
    );
  }

  const exportsList = Array.isArray(exportsQuery.data)
    ? exportsQuery.data
    : (exportsQuery.data?.items ?? []);

  const buildPayload = (): Schemas["Export"] => ({
    scope,
    cover: {},
    report: latestQcReport && !latestQcReport.stale ? latestQcReport.id : undefined,
    roles: scope === "single" || scope === "animation" ? [selectedRoleId as Schemas["Draft"]["role"]] : undefined,
  });

  const handlePreflight = async () => {
    try {
      const res = await apiRequest<Record<string, unknown>>(
        `/api/v1/projects/${activeProjectId}/exports/preflight`,
        { method: "POST", body: buildPayload() }
      );
      setPreflight(res);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleExport = async () => {
    try {
      const job = await apiRequest<Schemas["Job"]>(`/api/v1/projects/${activeProjectId}/exports`, {
        method: "POST",
        idempotencyKey: newIdempotencyKey(),
        body: buildPayload(),
      });
      setActiveJobId(job.id);
      pushNotice("info", `Đã tạo job Export (${scope}).`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleDownloadZip = async (exp: Schemas["ExportView"]) => {
    setDownloadingId(exp.id);
    try {
      const blob = await fetchAuthenticatedBlob(exp.download_url);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = exp.name.endsWith(".zip") ? exp.name : `${exp.name}.zip`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      pushNotice("success", `Đã tải ${a.download} (${blob.size} bytes).`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="h-full grid grid-cols-1 lg:grid-cols-12 gap-3 p-3 overflow-y-auto">
      {/* Left: Scope & Preflight Gate */}
      <section
        className="lg:col-span-5 rounded-lg border p-3 space-y-3"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <h1 className="text-sm font-semibold">Export Center (Snapshot & ZIP thật)</h1>

        <label className="flex flex-col gap-1 text-xs">
          <span style={{ color: "var(--text-secondary)" }}>Phạm vi Export</span>
          <select
            value={scope}
            onChange={(e) => setScope(e.target.value as ExportScope)}
            className="h-8 px-2 rounded border text-xs"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            <option value="full">Full Cursor Pack (17 PNG + 3 ANI + 3 Preview + Cover 512 + 4 QC Sheets + Manifest)</option>
            <option value="single">Single Role ({selectedRoleId})</option>
            <option value="animation">Single Animation ({selectedRoleId})</option>
            <option value="source">Source Project / Snapshot</option>
          </select>
        </label>

        <div className="flex gap-2">
          <button
            type="button"
            onClick={handlePreflight}
            className="h-8 px-3 rounded border text-xs cursor-pointer flex-1"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            Kiểm tra điều kiện (Preflight)
          </button>
          <button
            type="button"
            onClick={handleExport}
            className="h-8 px-3 inline-flex items-center justify-center gap-1.5 rounded text-xs font-medium cursor-pointer flex-1"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <Export size={14} aria-hidden="true" />
            <span>Tạo Export ZIP</span>
          </button>
        </div>

        {preflight && (
          <div
            className="p-2.5 rounded border text-xs space-y-1.5"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            <div className="flex items-center gap-1.5 font-medium">
              {preflight.ready ? (
                <>
                  <CheckCircle size={14} style={{ color: "var(--status-approved)" }} aria-hidden="true" />
                  <span style={{ color: "var(--status-approved)" }}>Đủ điều kiện Export</span>
                </>
              ) : (
                <>
                  <XCircle size={14} style={{ color: "var(--status-error)" }} aria-hidden="true" />
                  <span style={{ color: "var(--status-error)" }}>Chưa đạt điều kiện Export</span>
                </>
              )}
            </div>
            <pre className="overflow-auto max-h-48 font-mono-tech text-[10px]" style={{ color: "var(--text-secondary)" }}>
              {JSON.stringify(preflight, null, 2)}
            </pre>
          </div>
        )}
      </section>

      {/* Right: Export History & Download */}
      <section
        className="lg:col-span-7 rounded-lg border p-3 space-y-3 overflow-y-auto"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          Lịch sử Export & Artifact đã xác minh ({exportsList.length})
        </h2>

        {exportsList.length === 0 ? (
          <div className="py-8 text-center text-xs" style={{ color: "var(--text-muted)" }}>
            Chưa có bản export nào. Hãy chạy Preflight rồi nhấn &ldquo;Tạo Export ZIP&rdquo;.
          </div>
        ) : (
          <div className="space-y-2">
            {exportsList.map((exp) => (
              <div
                key={exp.id}
                className="p-3 rounded border space-y-2"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="font-mono-tech text-xs font-semibold truncate">{exp.name}</div>
                    <div className="text-[11px] font-mono-tech" style={{ color: "var(--text-secondary)" }}>
                      scope: {exp.scope} · verify: {exp.verification} · sha256: {exp.hash.slice(0, 12)}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={downloadingId === exp.id}
                    onClick={() => handleDownloadZip(exp)}
                    className="h-8 px-3 inline-flex items-center gap-1.5 rounded text-xs font-medium cursor-pointer shrink-0 disabled:opacity-50"
                    style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
                  >
                    <DownloadSimple size={14} aria-hidden="true" />
                    <span>{downloadingId === exp.id ? "Đang tải..." : "Tải ZIP thật"}</span>
                  </button>
                </div>

                {exp.manifest && (
                  <details className="text-xs">
                    <summary className="cursor-pointer text-[11px]" style={{ color: "var(--text-secondary)" }}>
                      Xem Manifest JSON
                    </summary>
                    <pre className="mt-1.5 p-2 rounded border overflow-auto max-h-48 font-mono-tech text-[10px]" style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}>
                      {JSON.stringify(exp.manifest, null, 2)}
                    </pre>
                  </details>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
