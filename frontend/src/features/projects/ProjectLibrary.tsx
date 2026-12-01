import { useMemo, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useQueryClient } from "@tanstack/react-query";
import {
  Copy,
  DownloadSimple,
  FolderOpen,
  MagnifyingGlass,
  Plus,
  Trash,
  UploadSimple,
  X,
} from "@phosphor-icons/react";
import { apiRequest, formatApiErrorVi, getRuntimeConfig } from "../../api/client";
import { useCapabilities, useProjects } from "../../api/hooks";
import type { Schemas } from "../../api/api.generated";
import { useWorkspaceStore } from "../../app/store/workspaceStore";
import { AuthImage } from "../../components/AuthImage";

function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "") || "cursor-pack";
}

export function ProjectLibrary() {
  const qc = useQueryClient();
  const { token } = getRuntimeConfig();
  const {
    activeProjectId,
    setActiveProjectId,
    setActiveSection,
    setConnectionModalOpen,
    pushNotice,
  } = useWorkspaceStore();

  const projectsQuery = useProjects(0, 50);
  const capabilitiesQuery = useCapabilities();

  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState<"updated" | "name" | "completion">("updated");
  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [newSlug, setNewSlug] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newFamily, setNewFamily] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<Schemas["Summary"] | null>(null);
  const [renameTarget, setRenameTarget] = useState<Schemas["Summary"] | null>(null);
  const [renameValue, setRenameValue] = useState("");

  const familyKeys = useMemo(
    () => Object.keys(capabilitiesQuery.data?.families ?? {}),
    [capabilitiesQuery.data]
  );

  const selectedFamily = newFamily || familyKeys[0] || "crystal";

  const filtered = useMemo(() => {
    const items = projectsQuery.data?.items ?? [];
    const q = search.trim().toLowerCase();
    const list = q
      ? items.filter(
          (p) => p.name.toLowerCase().includes(q) || p.slug.toLowerCase().includes(q)
        )
      : [...items];

    list.sort((a, b) => {
      if (sortBy === "name") return a.name.localeCompare(b.name);
      if (sortBy === "completion") return b.complete_roles - a.complete_roles;
      return b.updated.localeCompare(a.updated);
    });
    return list;
  }, [projectsQuery.data, search, sortBy]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    setSubmitting(true);
    try {
      const fam = capabilitiesQuery.data?.families[selectedFamily];
      const created = await apiRequest<Schemas["ProjectView"]>("/api/v1/projects", {
        method: "POST",
        body: {
          name: newName.trim(),
          concept: {
            schema_version: 2,
            slug: newSlug.trim() || slugify(newName),
            name: newName.trim(),
            family: selectedFamily,
            description: newDesc.trim(),
            style: fam?.style ?? {},
            roles: {},
            preferences: {},
            assets: {},
          },
        } satisfies Schemas["Create"],
      });
      await qc.invalidateQueries({ queryKey: ["projects"] });
      setActiveProjectId(created.id);
      setActiveSection("concept");
      setCreateOpen(false);
      setNewName("");
      setNewSlug("");
      setNewDesc("");
      pushNotice("success", `Đã tạo project "${created.name}".`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDuplicate = async (p: Schemas["Summary"]) => {
    try {
      await apiRequest(`/api/v1/projects/${p.id}/duplicate`, {
        method: "POST",
        body: { name: `${p.name} (Copy)` } satisfies Schemas["Name"],
      });
      await qc.invalidateQueries({ queryKey: ["projects"] });
      pushNotice("success", `Đã nhân bản "${p.name}".`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleRename = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!renameTarget || !renameValue.trim()) return;
    try {
      await apiRequest(`/api/v1/projects/${renameTarget.id}`, {
        method: "PATCH",
        body: {
          version: renameTarget.version,
          name: renameValue.trim(),
        } satisfies Schemas["Update"],
      });
      await qc.invalidateQueries({ queryKey: ["projects"] });
      setRenameTarget(null);
      pushNotice("success", "Đã đổi tên project.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await apiRequest(`/api/v1/projects/${deleteTarget.id}`, {
        method: "DELETE",
        query: { version: deleteTarget.version, confirm: true },
      });
      if (activeProjectId === deleteTarget.id) {
        setActiveProjectId(null);
      }
      await qc.invalidateQueries({ queryKey: ["projects"] });
      setDeleteTarget(null);
      pushNotice("info", `Đã xóa project "${deleteTarget.name}".`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleCreateBackup = async () => {
    try {
      const res = await apiRequest<{ id?: string; backup_id?: string }>(
        "/api/v1/workspace/backups",
        { method: "POST" }
      );
      pushNotice("success", `Đã tạo backup workspace (${res.id ?? res.backup_id ?? "OK"}).`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const handleImportAndRestoreBackup = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const fd = new FormData();
      fd.append("file", file);
      const imp = await apiRequest<{ id?: string; backup_id?: string }>(
        "/api/v1/workspace/backups/import",
        { method: "POST", formData: fd }
      );
      const bid = imp.id ?? imp.backup_id;
      if (!bid) throw new Error("Không nhận được Backup ID từ Backend");
      const res = await apiRequest<{ slot?: string; restored_slot?: string }>(
        `/api/v1/workspace/backups/${bid}/restore`,
        { method: "POST", body: { confirm: true } satisfies Schemas["Confirm"] }
      );
      const slot = res.slot ?? res.restored_slot ?? bid;
      pushNotice("success", `Đã restore backup vào slot ${slot}. Khởi động lại server với --restored-slot ${slot} để mở.`);
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    } finally {
      e.target.value = "";
    }
  };

  if (!token) {
    return (
      <div className="h-full flex items-center justify-center p-6">
        <div
          className="max-w-md p-5 rounded-lg border space-y-3 text-center"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <h2 className="text-sm font-semibold">Chưa kết nối phiên Backend Local</h2>
          <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
            Vui lòng nhập Bearer Token của `backend.serve` để truy cập danh sách project thực tế.
          </p>
          <button
            type="button"
            onClick={() => setConnectionModalOpen(true)}
            className="h-8 px-4 rounded text-xs font-medium cursor-pointer"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            Cấu hình kết nối Backend
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col p-4 gap-3 overflow-y-auto">
      {/* Header & Controls */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-base font-semibold">Thư viện Cursor Pack Projects</h1>
          <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
            Quản lý project local từ Backend SQLite + immutable object store
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleCreateBackup}
            className="h-8 px-3 inline-flex items-center gap-1.5 rounded border text-xs cursor-pointer"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <DownloadSimple size={14} aria-hidden="true" />
            <span>Backup Workspace</span>
          </button>
          <label
            className="h-8 px-3 inline-flex items-center gap-1.5 rounded border text-xs cursor-pointer"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <UploadSimple size={14} aria-hidden="true" />
            <span>Restore Backup</span>
            <input type="file" accept=".zip" onChange={handleImportAndRestoreBackup} className="hidden" />
          </label>
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="h-8 px-3 inline-flex items-center gap-1.5 rounded text-xs font-medium cursor-pointer"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <Plus size={14} aria-hidden="true" />
            <span>Tạo Project Mới</span>
          </button>
        </div>
      </div>

      {/* Search & Sort */}
      <div className="flex items-center gap-2 flex-wrap">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <MagnifyingGlass
            size={14}
            className="absolute left-2.5 top-1/2 -translate-y-1/2"
            style={{ color: "var(--text-secondary)" }}
            aria-hidden="true"
          />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Tìm theo tên hoặc slug..."
            aria-label="Tìm kiếm project"
            className="w-full h-8 pl-8 pr-2.5 rounded border text-xs"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          />
        </div>

        <label className="flex items-center gap-1.5 text-xs">
          <span style={{ color: "var(--text-secondary)" }}>Sắp xếp:</span>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as "updated" | "name" | "completion")}
            className="h-8 px-2 rounded border text-xs"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <option value="updated">Mới chỉnh sửa</option>
            <option value="name">Tên A-Z</option>
            <option value="completion">Tiến độ Role</option>
          </select>
        </label>
      </div>

      {/* Loading / Error / Empty / List */}
      {projectsQuery.isLoading && (
        <div className="text-xs p-6 text-center" style={{ color: "var(--text-secondary)" }} aria-busy="true">
          Đang tải danh sách project từ Backend...
        </div>
      )}

      {projectsQuery.isError && (
        <div
          role="alert"
          className="p-3 rounded border text-xs"
          style={{
            background: "var(--status-error-bg)",
            borderColor: "var(--status-error)",
            color: "var(--status-error)",
          }}
        >
          {formatApiErrorVi(projectsQuery.error)}
        </div>
      )}

      {!projectsQuery.isLoading && !projectsQuery.isError && filtered.length === 0 && (
        <div
          className="p-8 rounded-lg border text-center space-y-2"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
        >
          <p className="text-sm font-medium">Chưa có project nào phù hợp</p>
          <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
            Nhấn &ldquo;Tạo Project Mới&rdquo; để khởi tạo bộ con trỏ chuột đầu tiên.
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
        {filtered.map((p) => {
          const isCurrent = p.id === activeProjectId;
          const qcStatus = String((p.qc as Record<string, unknown>)?.status ?? "not_run");

          return (
            <div
              key={p.id}
              className="rounded-lg border p-3 flex flex-col gap-2.5"
              style={{
                background: "var(--surface-panel)",
                borderColor: isCurrent ? "var(--accent-primary)" : "var(--border-subtle)",
              }}
            >
              <div className="flex items-start gap-3">
                <div
                  className="w-14 h-14 rounded border shrink-0 flex items-center justify-center overflow-hidden bg-checkerboard"
                  style={{ borderColor: "var(--border-strong)" }}
                >
                  <AuthImage
                    src={p.thumbnail_url}
                    alt={`Thumbnail ${p.name}`}
                    className="w-full h-full object-contain"
                    fallback={
                      <FolderOpen size={20} style={{ color: "var(--text-muted)" }} aria-hidden="true" />
                    }
                  />
                </div>

                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="text-sm font-semibold truncate">{p.name}</h2>
                    {isCurrent && (
                      <span
                        className="text-[10px] px-1.5 py-0.5 rounded font-medium shrink-0"
                        style={{ background: "var(--accent-subtle)", color: "var(--focus-ring)" }}
                      >
                        Đang mở
                      </span>
                    )}
                  </div>
                  <div className="text-[11px] font-mono-tech truncate" style={{ color: "var(--text-secondary)" }}>
                    {p.slug} · v{p.version}
                  </div>
                  <div className="text-[11px] mt-1" style={{ color: "var(--text-muted)" }}>
                    Sửa: {new Date(p.updated).toLocaleString("vi-VN")}
                  </div>
                </div>
              </div>

              {/* Metrics */}
              <div
                className="grid grid-cols-3 gap-1.5 p-2 rounded text-[11px]"
                style={{ background: "var(--surface-elevated)" }}
              >
                <div>
                  <span style={{ color: "var(--text-secondary)" }}>Roles: </span>
                  <span className="font-mono-tech font-medium">{p.complete_roles}/17</span>
                </div>
                <div>
                  <span style={{ color: "var(--text-secondary)" }}>Duyệt: </span>
                  <span className="font-mono-tech font-medium">{p.approved_roles}/17</span>
                </div>
                <div>
                  <span style={{ color: "var(--text-secondary)" }}>ANI: </span>
                  <span className="font-mono-tech font-medium">{p.complete_animations}/3</span>
                </div>
                <div>
                  <span style={{ color: "var(--text-secondary)" }}>Khóa: </span>
                  <span className="font-mono-tech">{p.locked_roles}</span>
                </div>
                <div>
                  <span style={{ color: "var(--text-secondary)" }}>QC: </span>
                  <span className="font-mono-tech">{qcStatus}</span>
                </div>
                <div className="truncate">
                  <span style={{ color: "var(--text-secondary)" }}>ZIP: </span>
                  <span className="font-mono-tech">{p.latest_export ? "Có" : "Chưa"}</span>
                </div>
              </div>

              {/* Actions */}
              <div className="flex items-center justify-between gap-1.5 pt-1">
                <button
                  type="button"
                  onClick={() => {
                    setActiveProjectId(p.id);
                    setActiveSection("roles");
                  }}
                  className="h-7 px-3 rounded text-xs font-medium cursor-pointer flex-1"
                  style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
                >
                  Mở Studio
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setRenameTarget(p);
                    setRenameValue(p.name);
                  }}
                  className="h-7 px-2 rounded border text-xs cursor-pointer"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                >
                  Đổi tên
                </button>
                <button
                  type="button"
                  onClick={() => handleDuplicate(p)}
                  aria-label={`Nhân bản ${p.name}`}
                  title="Nhân bản project"
                  className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                >
                  <Copy size={14} aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => setDeleteTarget(p)}
                  aria-label={`Xóa ${p.name}`}
                  title="Xóa project"
                  className="h-7 w-7 inline-flex items-center justify-center rounded border cursor-pointer"
                  style={{
                    background: "var(--surface-elevated)",
                    borderColor: "var(--border-subtle)",
                    color: "var(--status-error)",
                  }}
                >
                  <Trash size={14} aria-hidden="true" />
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Create Project Dialog */}
      <Dialog.Root open={createOpen} onOpenChange={setCreateOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/60 z-40" />
          <Dialog.Content
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[440px] max-w-[92vw] rounded-lg border p-4 z-50 space-y-3"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <div className="flex items-center justify-between">
              <Dialog.Title className="text-sm font-semibold">Tạo Cursor Pack Project Mới</Dialog.Title>
              <Dialog.Close asChild>
                <button type="button" aria-label="Đóng" className="h-7 w-7 inline-flex items-center justify-center rounded cursor-pointer">
                  <X size={15} aria-hidden="true" />
                </button>
              </Dialog.Close>
            </div>
            <form onSubmit={handleCreate} className="space-y-3">
              <label className="flex flex-col gap-1 text-xs">
                <span>Tên Project</span>
                <input
                  type="text"
                  required
                  value={newName}
                  onChange={(e) => {
                    setNewName(e.target.value);
                    if (!newSlug) setNewSlug(slugify(e.target.value));
                  }}
                  placeholder="Ví dụ: Crystal Frost"
                  className="h-8 px-2.5 rounded border text-xs"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                />
              </label>

              <label className="flex flex-col gap-1 text-xs">
                <span>Slug (ID xuất file)</span>
                <input
                  type="text"
                  value={newSlug}
                  onChange={(e) => setNewSlug(e.target.value)}
                  placeholder="crystal-frost"
                  className="h-8 px-2.5 rounded border font-mono-tech text-xs"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                />
              </label>

              <label className="flex flex-col gap-1 text-xs">
                <span>Shape Family (Từ Backend Capabilities)</span>
                <select
                  value={selectedFamily}
                  onChange={(e) => setNewFamily(e.target.value)}
                  className="h-8 px-2 rounded border text-xs"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                >
                  {(familyKeys.length > 0 ? familyKeys : ["crystal", "leaf", "flowing", "pixel"]).map((fam) => (
                    <option key={fam} value={fam}>
                      {fam}
                    </option>
                  ))}
                </select>
              </label>

              <label className="flex flex-col gap-1 text-xs">
                <span>Mô tả ý tưởng (Metadata)</span>
                <textarea
                  rows={2}
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  placeholder="Ghi chú phong cách, màu sắc mong muốn..."
                  className="p-2 rounded border text-xs"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                />
              </label>

              <div className="flex justify-end gap-2 pt-2">
                <Dialog.Close asChild>
                  <button
                    type="button"
                    className="h-8 px-3 rounded border text-xs cursor-pointer"
                    style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                  >
                    Hủy
                  </button>
                </Dialog.Close>
                <button
                  type="submit"
                  disabled={submitting}
                  className="h-8 px-3 rounded text-xs font-medium cursor-pointer disabled:opacity-50"
                  style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
                >
                  {submitting ? "Đang tạo..." : "Tạo Project"}
                </button>
              </div>
            </form>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      {/* Rename Dialog */}
      <Dialog.Root open={Boolean(renameTarget)} onOpenChange={(o) => !o && setRenameTarget(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/60 z-40" />
          <Dialog.Content
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[380px] max-w-[92vw] rounded-lg border p-4 z-50 space-y-3"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <Dialog.Title className="text-sm font-semibold">Đổi tên Project</Dialog.Title>
            <form onSubmit={handleRename} className="space-y-3">
              <input
                type="text"
                required
                value={renameValue}
                onChange={(e) => setRenameValue(e.target.value)}
                className="w-full h-8 px-2.5 rounded border text-xs"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setRenameTarget(null)}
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
                  Lưu
                </button>
              </div>
            </form>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      {/* Delete Confirmation Dialog */}
      <Dialog.Root open={Boolean(deleteTarget)} onOpenChange={(o) => !o && setDeleteTarget(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/60 z-40" />
          <Dialog.Content
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[400px] max-w-[92vw] rounded-lg border p-4 z-50 space-y-3"
            style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
          >
            <Dialog.Title className="text-sm font-semibold">Xác nhận xóa Project</Dialog.Title>
            <Dialog.Description className="text-xs" style={{ color: "var(--text-secondary)" }}>
              Bạn có chắc muốn xóa project <strong>{deleteTarget?.name}</strong>? Hành động này sẽ xóa metadata trong workspace hiện tại.
            </Dialog.Description>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setDeleteTarget(null)}
                className="h-8 px-3 rounded border text-xs cursor-pointer"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              >
                Hủy
              </button>
              <button
                type="button"
                onClick={handleDelete}
                className="h-8 px-3 rounded text-xs font-medium cursor-pointer"
                style={{ background: "var(--status-error)", color: "#ffffff" }}
              >
                Xác nhận xóa
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
