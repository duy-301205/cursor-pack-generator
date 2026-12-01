import { describe, expect, it } from "vitest";
import { useWorkspaceStore } from "./workspaceStore";

describe("workspaceStore", () => {
  it("preserves selectedRoleId and previewBg when switching workspaces", () => {
    const store = useWorkspaceStore.getState();
    store.setSelectedRoleId("working");
    store.setPreviewBg("dark");
    store.setActiveSection("roles");
    store.setActiveSection("animation");
    store.setActiveSection("qc");

    const next = useWorkspaceStore.getState();
    expect(next.selectedRoleId).toBe("working");
    expect(next.previewBg).toBe("dark");
    expect(next.activeSection).toBe("qc");
  });

  it("clamps zoom level between 1 and 16", () => {
    const store = useWorkspaceStore.getState();
    store.setZoom(0);
    expect(useWorkspaceStore.getState().zoom).toBe(1);
    store.setZoom(32);
    expect(useWorkspaceStore.getState().zoom).toBe(16);
  });

  it("pushes and dismisses error/info notices", () => {
    const store = useWorkspaceStore.getState();
    store.pushNotice("error", "Lỗi test");
    const notices = useWorkspaceStore.getState().notices;
    expect(notices.length).toBeGreaterThan(0);
    const lastId = notices[notices.length - 1]!.id;
    store.dismissNotice(lastId);
    expect(useWorkspaceStore.getState().notices.some((n) => n.id === lastId)).toBe(false);
  });
});
