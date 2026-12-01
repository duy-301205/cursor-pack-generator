import { ArrowClockwise, CheckCircle, SpinnerGap, Warning, X, XCircle } from "@phosphor-icons/react";
import { apiRequest, formatApiErrorVi } from "../api/client";
import { useJobPolling } from "../api/hooks";
import type { Schemas } from "../api/api.generated";
import { useWorkspaceStore } from "../app/store/workspaceStore";

export function JobBanner() {
  const { activeProjectId, activeJobId, setActiveJobId, pushNotice } = useWorkspaceStore();
  const { data: job } = useJobPolling(activeProjectId, activeJobId);

  if (!activeProjectId || !activeJobId || !job) return null;

  const isActive = job.state === "queued" || job.state === "running";

  const handleCancel = async () => {
    try {
      await apiRequest<Schemas["Job"]>(
        `/api/v1/projects/${activeProjectId}/jobs/${job.id}/cancel`,
        { method: "POST" }
      );
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleRetry = async () => {
    try {
      const next = await apiRequest<Schemas["Job"]>(
        `/api/v1/projects/${activeProjectId}/jobs/${job.id}/retry`,
        { method: "POST" }
      );
      setActiveJobId(next.id);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  return (
    <div
      className="px-3 py-1.5 border-b flex items-center justify-between gap-3 text-xs shrink-0"
      style={{
        background:
          job.state === "failed"
            ? "var(--status-error-bg)"
            : job.state === "succeeded"
              ? "var(--status-approved-bg)"
              : "var(--surface-elevated)",
        borderColor: "var(--border-subtle)",
      }}
      role="status"
      aria-live="polite"
    >
      <div className="flex items-center gap-2 min-w-0">
        {isActive && <SpinnerGap size={14} className="animate-spin shrink-0" aria-hidden="true" />}
        {job.state === "succeeded" && (
          <CheckCircle size={14} style={{ color: "var(--status-approved)" }} aria-hidden="true" />
        )}
        {job.state === "failed" && (
          <XCircle size={14} style={{ color: "var(--status-error)" }} aria-hidden="true" />
        )}
        {job.state === "canceled" && (
          <Warning size={14} style={{ color: "var(--status-locked)" }} aria-hidden="true" />
        )}

        <span className="font-mono-tech font-medium">{job.kind}</span>
        <span style={{ color: "var(--text-secondary)" }}>
          Stage: <strong>{job.stage}</strong>
        </span>
        <span className="font-mono-tech">
          ({job.done}/{job.total}
          {job.progress !== null ? ` · ${Math.round(job.progress * 100)}%` : ""})
        </span>
        {job.error && (
          <span className="truncate" style={{ color: "var(--status-error)" }}>
            {String((job.error as Record<string, unknown>).message ?? "Job thất bại")}
          </span>
        )}
      </div>

      <div className="flex items-center gap-1.5 shrink-0">
        {isActive && job.can_cancel && (
          <button
            type="button"
            onClick={handleCancel}
            className="h-6 px-2 rounded border text-[11px] cursor-pointer"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            Hủy Job
          </button>
        )}
        {!isActive && job.can_retry && (
          <button
            type="button"
            onClick={handleRetry}
            className="h-6 px-2 inline-flex items-center gap-1 rounded border text-[11px] cursor-pointer"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <ArrowClockwise size={12} aria-hidden="true" />
            <span>Thử lại</span>
          </button>
        )}
        {!isActive && (
          <button
            type="button"
            onClick={() => setActiveJobId(null)}
            aria-label="Ẩn thanh trạng thái job"
            className="h-6 w-6 inline-flex items-center justify-center rounded cursor-pointer"
          >
            <X size={13} aria-hidden="true" />
          </button>
        )}
      </div>
    </div>
  );
}
