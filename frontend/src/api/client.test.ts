import { describe, expect, it } from "vitest";
import { ApiError, formatApiErrorVi, newIdempotencyKey } from "./client";
import { ALL_17_ROLES, ROLE_LABELS_VI } from "../app/locale/vi";

describe("Frontend Foundation & Contract Checks", () => {
  it("contains all 17 Windows cursor roles in Vietnamese locale", () => {
    expect(ALL_17_ROLES).toHaveLength(17);
    for (const role of ALL_17_ROLES) {
      expect(ROLE_LABELS_VI[role].label.length).toBeGreaterThan(0);
    }
  });

  it("maps Backend Problem codes to user-friendly Vietnamese messages", () => {
    const locked = new ApiError(423, { code: "role_locked", message: "locked", request_id: "req-1" }, "locked");
    expect(formatApiErrorVi(locked)).toContain("đang bị khóa");

    const conflict = new ApiError(409, { code: "revision_conflict", message: "conflict" }, "conflict");
    expect(formatApiErrorVi(conflict)).toContain("xung đột revision");

    const generic = new ApiError(500, { code: "internal", message: "Disk full", request_id: "req-99" }, "fail");
    expect(formatApiErrorVi(generic)).toContain("req-99");
  });

  it("generates unique idempotency keys", () => {
    const a = newIdempotencyKey();
    const b = newIdempotencyKey();
    expect(a).not.toBe(b);
    expect(a.length).toBeGreaterThan(8);
  });
});
