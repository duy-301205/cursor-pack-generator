import { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useQueryClient } from "@tanstack/react-query";
import { CheckCircle, Warning, X } from "@phosphor-icons/react";
import { clearRuntimeToken, getRuntimeConfig, setRuntimeConfig } from "../api/client";
import { useHealth, useReady } from "../api/hooks";
import { useWorkspaceStore } from "../app/store/workspaceStore";

export function ConnectionDialog() {
  const { connectionModalOpen, setConnectionModalOpen, pushNotice } = useWorkspaceStore();
  const qc = useQueryClient();
  const initial = getRuntimeConfig();
  const [baseUrl, setBaseUrl] = useState(initial.baseUrl);
  const [token, setToken] = useState(initial.token);

  const health = useHealth();
  const ready = useReady();

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setRuntimeConfig({ baseUrl, token });
    qc.invalidateQueries();
    pushNotice("info", "Đã cập nhật cấu hình kết nối Backend local.");
    setConnectionModalOpen(false);
  };

  return (
    <Dialog.Root open={connectionModalOpen} onOpenChange={setConnectionModalOpen}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/60 z-40" />
        <Dialog.Content
          className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[460px] max-w-[92vw] rounded-lg border p-4 z-50 space-y-4"
          style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
        >
          <div className="flex items-center justify-between">
            <Dialog.Title className="text-sm font-semibold">
              Kết nối Backend Local (Loopback API v1)
            </Dialog.Title>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label="Đóng hộp thoại kết nối"
                className="h-7 w-7 inline-flex items-center justify-center rounded cursor-pointer"
              >
                <X size={15} aria-hidden="true" />
              </button>
            </Dialog.Close>
          </div>

          <Dialog.Description className="text-xs" style={{ color: "var(--text-secondary)" }}>
            Token phiên chỉ lưu trong bộ nhớ phiên (`sessionStorage`), không ghi vào source hoặc URL.
          </Dialog.Description>

          <div
            className="p-2.5 rounded border text-xs space-y-1"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            <div className="flex items-center justify-between">
              <span>Backend /health:</span>
              {health.data ? (
                <span className="inline-flex items-center gap-1" style={{ color: "var(--status-approved)" }}>
                  <CheckCircle size={13} aria-hidden="true" />
                  <span>{health.data.status} ({health.data.api_version})</span>
                </span>
              ) : (
                <span className="inline-flex items-center gap-1" style={{ color: "var(--status-error)" }}>
                  <Warning size={13} aria-hidden="true" />
                  <span>Chưa kết nối</span>
                </span>
              )}
            </div>
            <div className="flex items-center justify-between">
              <span>Backend /ready (Bearer):</span>
              {ready.data?.ready ? (
                <span className="inline-flex items-center gap-1" style={{ color: "var(--status-approved)" }}>
                  <CheckCircle size={13} aria-hidden="true" />
                  <span>Sẵn sàng (Schema v{ready.data.schema_version})</span>
                </span>
              ) : (
                <span className="inline-flex items-center gap-1" style={{ color: "var(--status-locked)" }}>
                  <Warning size={13} aria-hidden="true" />
                  <span>{initial.token ? "Token chưa hợp lệ / chưa sẵn sàng" : "Chưa nhập Token"}</span>
                </span>
              )}
            </div>
          </div>

          <form onSubmit={handleSave} className="space-y-3">
            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: "var(--text-secondary)" }}>Backend URL (Loopback)</span>
              <input
                type="url"
                required
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                placeholder="http://127.0.0.1:8765"
                className="h-8 px-2.5 rounded border font-mono-tech text-xs"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              />
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span style={{ color: "var(--text-secondary)" }}>CURSOR_API_TOKEN (Bearer)</span>
              <input
                type="password"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Dán token phiên từ backend.serve..."
                className="h-8 px-2.5 rounded border font-mono-tech text-xs"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              />
            </label>

            <div className="flex items-center justify-between pt-2">
              <button
                type="button"
                onClick={() => {
                  clearRuntimeToken();
                  setToken("");
                  qc.invalidateQueries();
                }}
                className="h-8 px-3 rounded border text-xs cursor-pointer"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
              >
                Xóa Token phiên
              </button>
              <div className="flex gap-2">
                <Dialog.Close asChild>
                  <button
                    type="button"
                    className="h-8 px-3 rounded border text-xs cursor-pointer"
                    style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
                  >
                    Đóng
                  </button>
                </Dialog.Close>
                <button
                  type="submit"
                  className="h-8 px-3 rounded text-xs font-medium cursor-pointer"
                  style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
                >
                  Lưu & Kết nối
                </button>
              </div>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
