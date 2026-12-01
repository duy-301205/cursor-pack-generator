import { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import * as Tabs from "@radix-ui/react-tabs";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, CheckCircle, ShieldCheck, Warning, XCircle } from "@phosphor-icons/react";
import { apiRequest, formatApiErrorVi, newIdempotencyKey } from "../../api/client";
import { getRolePngArtifactUrl } from "../../api/artifacts";
import { useRoles } from "../../api/hooks";
import type { Schemas } from "../../api/api.generated";
import { ALL_17_ROLES, type RoleId } from "../../app/locale/vi";
import { useWorkspaceStore } from "../../app/store/workspaceStore";
import { AuthImage } from "../../components/AuthImage";

export function QCStudio() {
  const qc = useQueryClient();
  const {
    activeProjectId,
    previewBg,
    setPreviewBg,
    setSelectedRoleId,
    setActiveSection,
    setActiveJobId,
    pushNotice,
  } = useWorkspaceStore();

  const rolesQuery = useRoles(activeProjectId);
  const roles = rolesQuery.data ?? [];
  const roleMap = new Map(roles.map((r) => [r.role as RoleId, r]));

  const qcListQuery = useQuery({
    queryKey: ["qc-list", activeProjectId],
    queryFn: () =>
      apiRequest<{ items?: Array<Schemas["ReportView"]> } | Array<Schemas["ReportView"]>>(
        `/api/v1/projects/${activeProjectId}/qc`
      ),
    enabled: Boolean(activeProjectId),
  });

  const reports = Array.isArray(qcListQuery.data)
    ? qcListQuery.data
    : (qcListQuery.data?.items ?? []);
  const latestReportId = reports[0]?.id ?? null;

  const reportQuery = useQuery({
    queryKey: ["qc-report", activeProjectId, latestReportId],
    queryFn: () =>
      apiRequest<Schemas["ReportView"]>(`/api/v1/projects/${activeProjectId}/qc/${latestReportId}`),
    enabled: Boolean(activeProjectId && latestReportId),
  });

  const [ackTarget, setAckTarget] = useState<Record<string, unknown> | null>(null);
  const [ackReason, setAckReason] = useState("");

  if (!activeProjectId) {
    return (
      <div className="h-full flex items-center justify-center p-6 text-xs" style={{ color: "var(--text-secondary)" }}>
        Hãy mở một project trong &ldquo;Dự án&rdquo; để chạy kiểm tra QC.
      </div>
    );
  }

  const report = reportQuery.data;
  const issues = (report?.issues ?? []) as Array<Record<string, unknown>>;
  const blockingCount = issues.filter(
    (i) => String(i.severity) === "error" || String(i.severity) === "blocking"
  ).length;
  const warningCount = issues.filter((i) => String(i.severity) === "warning").length;

  const handleRunQC = async () => {
    try {
      const job = await apiRequest<Schemas["Job"]>(`/api/v1/projects/${activeProjectId}/qc`, {
        method: "POST",
        idempotencyKey: newIdempotencyKey(),
        body: { roles: ALL_17_ROLES } satisfies Schemas["Selection"],
      });
      setActiveJobId(job.id);
      pushNotice("info", "Đã gửi job chạy QC kỹ thuật & kiểm tra ngưỡng.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleAcknowledge = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!report || !ackTarget || !ackReason.trim()) return;
    const issueId = String(ackTarget.id ?? "");
    try {
      await apiRequest(`/api/v1/projects/${activeProjectId}/qc/${report.id}/issues/${issueId}/ack`, {
        method: "POST",
        body: { reason: ackReason.trim() } satisfies Schemas["Warning"],
      });
      await qc.invalidateQueries({ queryKey: ["qc-report", activeProjectId, report.id] });
      await qc.invalidateQueries({ queryKey: ["roles", activeProjectId] });
      setAckTarget(null);
      setAckReason("");
      pushNotice("success", "Đã xác nhận cảnh báo QC.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  return (
    <div className="h-full flex flex-col p-3 gap-3 overflow-y-auto">
      {/* Top Summary */}
      <div
        className="p-3 rounded-lg border flex items-center justify-between flex-wrap gap-3"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center gap-3 flex-wrap">
          <h1 className="text-sm font-semibold">Quality Control Studio</h1>
          {report ? (
            <div className="flex items-center gap-2 text-xs">
              <span
                className="px-2 py-0.5 rounded inline-flex items-center gap-1"
                style={{ background: "var(--status-error-bg)", color: "var(--status-error)" }}
              >
                <XCircle size={13} aria-hidden="true" />
                Blocking: {blockingCount}
              </span>
              <span
                className="px-2 py-0.5 rounded inline-flex items-center gap-1"
                style={{ background: "var(--status-locked-bg)", color: "var(--status-locked)" }}
              >
                <Warning size={13} aria-hidden="true" />
                Warnings: {warningCount}
              </span>
              {report.stale && (
                <span className="px-2 py-0.5 rounded font-mono-tech text-[11px]" style={{ background: "var(--surface-elevated)", color: "var(--status-locked)" }}>
                  QC STALE — Cần chạy lại
                </span>
              )}
              <span className="text-[11px]" style={{ color: "var(--text-secondary)" }}>
                Visual Review: <strong>{report.visual_review}</strong>
              </span>
            </div>
          ) : (
            <span className="text-xs" style={{ color: "var(--text-secondary)" }}>
              Chưa có báo cáo QC cho project này.
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <div className="inline-flex rounded border overflow-hidden" style={{ borderColor: "var(--border-subtle)" }}>
            {(["checker", "light", "dark"] as const).map((bg) => (
              <button
                key={bg}
                type="button"
                aria-pressed={previewBg === bg}
                onClick={() => setPreviewBg(bg)}
                className="h-7 px-2 text-xs cursor-pointer"
                style={{
                  background: previewBg === bg ? "var(--accent-primary)" : "var(--surface-elevated)",
                  color: previewBg === bg ? "var(--on-accent-primary)" : "var(--text-primary)",
                }}
              >
                {bg === "checker" ? "Caro" : bg === "light" ? "Sáng" : "Tối"}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={handleRunQC}
            className="h-7 px-3 inline-flex items-center gap-1.5 rounded text-xs font-medium cursor-pointer"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <ShieldCheck size={14} aria-hidden="true" />
            <span>Chạy QC Toàn Bộ</span>
          </button>
        </div>
      </div>

      {/* Tabs: 17-Role Grid vs Comparison Sheet */}
      <Tabs.Root defaultValue="grid" className="space-y-3">
        <Tabs.List className="flex gap-1 border-b" style={{ borderColor: "var(--border-subtle)" }}>
          <Tabs.Trigger
            value="grid"
            className="px-3 py-1.5 text-xs font-medium cursor-pointer data-[state=active]:border-b-2"
            style={{ borderColor: "var(--accent-primary)" }}
          >
            Bảng 17 Role (48×48)
          </Tabs.Trigger>
          <Tabs.Trigger
            value="sheet"
            className="px-3 py-1.5 text-xs font-medium cursor-pointer data-[state=active]:border-b-2"
            style={{ borderColor: "var(--accent-primary)" }}
          >
            Comparison Sheet (Backend)
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="grid">
          <div className="grid grid-cols-3 sm:grid-cols-6 lg:grid-cols-9 gap-2">
            {ALL_17_ROLES.map((rid) => {
              const r = roleMap.get(rid);
              const bgClass = previewBg === "checker" ? "bg-checkerboard" : "";
              const bgColor =
                previewBg === "light" ? "#ffffff" : previewBg === "dark" ? "#111115" : undefined;
              return (
                <button
                  key={rid}
                  type="button"
                  onClick={() => {
                    setSelectedRoleId(rid);
                    setActiveSection("roles");
                  }}
                  className="p-2 rounded border flex flex-col items-center gap-1.5 cursor-pointer hover:border-blue-500"
                  style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
                >
                  <div
                    className={`w-12 h-12 border flex items-center justify-center ${bgClass}`}
                    style={{ borderColor: "var(--border-strong)", backgroundColor: bgColor }}
                  >
                    <AuthImage
                      src={getRolePngArtifactUrl(r)}
                      alt={rid}
                      width={48}
                      height={48}
                    />
                  </div>
                  <span className="font-mono-tech text-[10px] truncate w-full text-center">{rid}</span>
                </button>
              );
            })}
          </div>
        </Tabs.Content>

        <Tabs.Content value="sheet">
          <div
            className="p-3 rounded-lg border flex justify-center"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
          >
            <AuthImage
              src={`/api/v1/projects/${activeProjectId}/comparison`}
              alt="17-role comparison sheet"
              className="max-w-full h-auto"
              cacheBust={latestReportId ?? undefined}
              fallback={
                <p className="text-xs py-6" style={{ color: "var(--text-muted)" }}>
                  Chưa có comparison sheet từ Backend.
                </p>
              }
            />
          </div>
        </Tabs.Content>
      </Tabs.Root>

      {/* Issues Table */}
      <section
        className="rounded-lg border p-3 space-y-2"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          Danh sách Lỗi kỹ thuật & Cảnh báo ({issues.length})
        </h2>

        {issues.length === 0 ? (
          <div className="py-4 text-xs flex items-center gap-2" style={{ color: "var(--status-approved)" }}>
            <CheckCircle size={15} aria-hidden="true" />
            <span>Không ghi nhận issue nào trong báo cáo hiện tại.</span>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                  <th className="py-1.5 px-2">Severity</th>
                  <th className="py-1.5 px-2">Rule ID</th>
                  <th className="py-1.5 px-2">Role</th>
                  <th className="py-1.5 px-2">Chi tiết / Đo đạc</th>
                  <th className="py-1.5 px-2 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {issues.map((issue, idx) => {
                  const sev = String(issue.severity ?? "warning");
                  const isBlocking = sev === "error" || sev === "blocking";
                  const roleId = String(issue.role ?? "");
                  const acknowledged = Boolean(issue.acknowledged);
                  return (
                    <tr key={String(issue.id ?? idx)} className="border-b" style={{ borderColor: "var(--border-subtle)" }}>
                      <td className="py-2 px-2">
                        <span
                          className="px-1.5 py-0.5 rounded text-[10px] font-medium"
                          style={{
                            background: isBlocking ? "var(--status-error-bg)" : "var(--status-locked-bg)",
                            color: isBlocking ? "var(--status-error)" : "var(--status-locked)",
                          }}
                        >
                          {isBlocking ? "Blocking" : acknowledged ? "Warn (Ack)" : "Warning"}
                        </span>
                      </td>
                      <td className="py-2 px-2 font-mono-tech">{String(issue.rule_id ?? issue.rule ?? "-")}</td>
                      <td className="py-2 px-2 font-mono-tech">{roleId || "-"}</td>
                      <td className="py-2 px-2">
                        <div>{String(issue.message ?? "")}</div>
                        {Boolean(issue.remediation) && (
                          <div className="text-[11px]" style={{ color: "var(--text-secondary)" }}>
                            Gợi ý: {String(issue.remediation)}
                          </div>
                        )}
                      </td>
                      <td className="py-2 px-2 text-right space-x-1.5 whitespace-nowrap">
                        {roleId && (
                          <button
                            type="button"
                            onClick={() => {
                              setSelectedRoleId(roleId);
                              setActiveSection(
                                String(issue.kind ?? "").includes("anim") ? "animation" : "roles"
                              );
                            }}
                            className="h-6 px-2 inline-flex items-center gap-1 rounded border text-[11px] cursor-pointer"
                            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                          >
                            <span>Mở Role</span>
                            <ArrowRight size={11} aria-hidden="true" />
                          </button>
                        )}
                        {!isBlocking && !acknowledged && (
                          <button
                            type="button"
                            onClick={() => setAckTarget(issue)}
                            className="h-6 px-2 rounded border text-[11px] cursor-pointer"
                            style={{ background: "var(--surface-elevated)", borderColor: "var(--status-locked)", color: "var(--status-locked)" }}
                          >
                            Acknowledge
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Acknowledge Warning Dialog */}
      <Dialog.Root open={Boolean(ackTarget)} onOpenChange={(o) => !o && setAckTarget(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/60 z-40" />
          <Dialog.Content
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[400px] max-w-[92vw] rounded-lg border p-4 z-50 space-y-3"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <Dialog.Title className="text-sm font-semibold">Xác nhận cảnh báo thẩm mỹ (Acknowledge)</Dialog.Title>
            <form onSubmit={handleAcknowledge} className="space-y-3">
              <label className="flex flex-col gap-1 text-xs">
                <span>Lý do chấp nhận cảnh báo</span>
                <textarea
                  rows={3}
                  required
                  value={ackReason}
                  onChange={(e) => setAckReason(e.target.value)}
                  placeholder="Ví dụ: Đã kiểm tra ở 48×48 trên nền sáng/tối, đạt yêu cầu nghệ thuật..."
                  className="p-2 rounded border text-xs"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                />
              </label>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setAckTarget(null)}
                  className="h-8 px-3 rounded border text-xs cursor-pointer"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  className="h-8 px-3 rounded text-xs font-medium cursor-pointer"
                  style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
                >
                  Xác nhận
                </button>
              </div>
            </form>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
