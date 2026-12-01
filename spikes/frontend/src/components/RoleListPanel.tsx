import { useStudioStore } from "../store/studioStore";
import { StatusBadges } from "./StatusBadges";

export function RoleListPanel() {
  const { roles, selectedRoleId, selectRole } = useStudioStore();

  return (
    <div className="flex flex-col h-full" style={{ background: "var(--surface-panel)" }}>
      <div
        className="px-3 py-2 border-b flex items-center justify-between"
        style={{ borderColor: "var(--border-subtle)" }}
      >
        <span className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          17 Cursor Roles
        </span>
        <span className="text-[11px] font-mono-tech" style={{ color: "var(--text-muted)" }}>
          {roles.filter((r) => r.status.approval === "approved").length}/17
        </span>
      </div>

      <div className="flex-1 overflow-y-auto p-1.5 space-y-1" role="listbox" aria-label="Danh sách 17 cursor role">
        {roles.map((role) => {
          const isSelected = role.id === selectedRoleId;
          return (
            <button
              key={role.id}
              type="button"
              role="option"
              aria-selected={isSelected}
              onClick={() => selectRole(role.id)}
              className="w-full text-left p-2 rounded border flex flex-col gap-1 cursor-pointer transition-colors"
              style={{
                background: isSelected ? "var(--accent-subtle)" : "transparent",
                borderColor: isSelected ? "var(--accent-primary)" : "transparent",
              }}
            >
              <div className="flex items-center justify-between gap-1">
                <span className="font-mono-tech text-xs font-medium truncate">{role.id}</span>
                <span className="text-[11px] truncate" style={{ color: "var(--text-secondary)" }}>
                  {role.labelVi}
                </span>
              </div>
              <StatusBadges status={role.status} compact />
            </button>
          );
        })}
      </div>
    </div>
  );
}
