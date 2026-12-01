import {
  CheckCircle,
  Clock,
  Lock,
  SpinnerGap,
  Warning,
  XCircle,
} from "@phosphor-icons/react";
import type { RoleStatusModel } from "../types/studio";

export function StatusBadges({ status, compact = false }: { status: RoleStatusModel; compact?: boolean }) {
  return (
    <div className="flex items-center gap-1.5 flex-wrap">
      {/* 1. Approval */}
      {status.approval === "approved" && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] font-medium"
          style={{ background: "var(--status-approved-bg)", color: "var(--status-approved)" }}
          title="Approval: Đã duyệt"
        >
          <CheckCircle size={12} aria-hidden="true" />
          {!compact && <span>Approved</span>}
        </span>
      )}
      {status.approval === "needs_review" && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] font-medium"
          style={{ background: "var(--status-info-bg)", color: "var(--status-info)" }}
          title="Approval: Cần duyệt"
        >
          <Clock size={12} aria-hidden="true" />
          {!compact && <span>Review</span>}
        </span>
      )}

      {/* 2. Lock */}
      {status.lock === "locked" && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] font-medium"
          style={{ background: "var(--status-locked-bg)", color: "var(--status-locked)" }}
          title={status.lockReason ?? "Đã khóa"}
        >
          <Lock size={12} aria-hidden="true" />
          {!compact && <span>Locked</span>}
        </span>
      )}

      {/* 3. Job */}
      {status.job === "running" && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] font-medium"
          style={{ background: "var(--accent-subtle)", color: "var(--focus-ring)" }}
          title="Job: Đang xử lý (mock state)"
        >
          <SpinnerGap size={12} className="animate-spin" aria-hidden="true" />
          {!compact && <span>Job</span>}
        </span>
      )}

      {/* 4. QC */}
      {status.qc === "warning" && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] font-medium"
          style={{ background: "var(--status-locked-bg)", color: "var(--status-locked)" }}
          title="QC: Cảnh báo thẩm mỹ"
        >
          <Warning size={12} aria-hidden="true" />
          {!compact && <span>Warn</span>}
        </span>
      )}
      {status.qc === "blocking_error" && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] font-medium"
          style={{ background: "var(--status-error-bg)", color: "var(--status-error)" }}
          title="QC: Lỗi chặn export"
        >
          <XCircle size={12} aria-hidden="true" />
          {!compact && <span>Error</span>}
        </span>
      )}
      {status.qc === "stale" && !compact && (
        <span
          className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-mono-tech"
          style={{ background: "var(--surface-elevated)", color: "var(--text-secondary)" }}
          title="QC Stale: Đã chỉnh sửa sau lần QC cuối"
        >
          QC Stale
        </span>
      )}

      {/* 5. Revision */}
      {!compact && (
        <span
          className="text-[11px] font-mono-tech px-1 rounded"
          style={{ color: "var(--text-secondary)" }}
        >
          r{status.revision}{status.isDirty ? "*" : ""}
        </span>
      )}
    </div>
  );
}
