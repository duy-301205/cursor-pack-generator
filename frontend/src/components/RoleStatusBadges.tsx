import { CheckCircle, Clock, Export, Lock, SpinnerGap, Warning, XCircle } from "@phosphor-icons/react";
import type { Schemas } from "../api/api.generated";

export function RoleStatusBadges({
  role,
  compact = false,
}: {
  role: Schemas["RoleView"];
  compact?: boolean;
}) {
  const approval = role.approval as { approved?: boolean; actor?: string } | null;
  const isApproved = Boolean(approval?.approved);
  const isFixtureApproval =
    isApproved &&
    (approval?.actor === "http-test-fixture" || approval?.actor === "integration-test-fixture");
  const jobState = (role.job as { state?: string } | null)?.state;

  return (
    <div className="flex items-center gap-1 flex-wrap">
      {/* 1. Approval (distinguish real user vs test fixture) */}
      {isApproved ? (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium"
          style={{
            background: isFixtureApproval ? "var(--status-info-bg)" : "var(--status-approved-bg)",
            color: isFixtureApproval ? "var(--status-info)" : "var(--status-approved)",
          }}
          title={
            isFixtureApproval
              ? `Fixture approval (${approval?.actor}) — không phải duyệt thị giác thực tế`
              : `Approved bởi ${approval?.actor ?? "designer"}`
          }
        >
          <CheckCircle size={11} aria-hidden="true" />
          {!compact && <span>{isFixtureApproval ? "Fixture" : "Approved"}</span>}
        </span>
      ) : (
        !compact && (
          <span
            className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px]"
            style={{ background: "var(--surface-elevated)", color: "var(--text-secondary)" }}
          >
            <Clock size={11} aria-hidden="true" />
            <span>Chưa duyệt</span>
          </span>
        )
      )}

      {/* 2. Lock */}
      {role.locked && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium"
          style={{ background: "var(--status-locked-bg)", color: "var(--status-locked)" }}
          title="Role đã khóa — bảo vệ khỏi ghi đè"
        >
          <Lock size={11} aria-hidden="true" />
          {!compact && <span>Locked</span>}
        </span>
      )}

      {/* 3. Job */}
      {(jobState === "queued" || jobState === "running") && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px]"
          style={{ background: "var(--accent-subtle)", color: "var(--focus-ring)" }}
        >
          <SpinnerGap size={11} className="animate-spin" aria-hidden="true" />
          {!compact && <span>{jobState}</span>}
        </span>
      )}

      {/* 4. QC */}
      {role.qc === "warning" && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px]"
          style={{ background: "var(--status-locked-bg)", color: "var(--status-locked)" }}
          title="QC có cảnh báo"
        >
          <Warning size={11} aria-hidden="true" />
          {!compact && <span>Warn</span>}
        </span>
      )}
      {(role.qc === "blocking" || role.qc === "failed" || role.qc === "error") && (
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px]"
          style={{ background: "var(--status-error-bg)", color: "var(--status-error)" }}
          title="QC có lỗi chặn export"
        >
          <XCircle size={11} aria-hidden="true" />
          {!compact && <span>QC Error</span>}
        </span>
      )}
      {role.qc === "stale" && !compact && (
        <span
          className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-mono-tech"
          style={{ background: "var(--surface-elevated)", color: "var(--text-secondary)" }}
        >
          QC Stale
        </span>
      )}

      {/* 5. Draft / Revision */}
      {role.draft_dirty && (
        <span
          className="text-[10px] font-mono-tech px-1 rounded"
          style={{ background: "var(--status-info-bg)", color: "var(--status-info)" }}
          title="Có bản nháp chưa commit"
        >
          Draft*
        </span>
      )}
      {!compact && role.current_revision && (
        <span className="text-[10px] font-mono-tech" style={{ color: "var(--text-muted)" }}>
          rev:{role.current_revision.slice(0, 6)}
        </span>
      )}

      {/* 6. Export */}
      {!compact && role.export_id && (
        <span
          className="inline-flex items-center gap-0.5 text-[10px]"
          style={{ color: "var(--status-approved)" }}
          title={`Đã export (${role.export_id})`}
        >
          <Export size={11} aria-hidden="true" />
        </span>
      )}
    </div>
  );
}
