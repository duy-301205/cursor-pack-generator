// @vitest-environment jsdom
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { RoleStatusBadges } from "./RoleStatusBadges";
import type { Schemas } from "../api/api.generated";

function makeRole(overrides: Partial<Schemas["RoleView"]> = {}): Schemas["RoleView"] {
  return {
    role: "pointer",
    contract: {},
    current_revision: "rev123456",
    animation_revision: null,
    approval: null,
    locked: false,
    draft_dirty: false,
    job: null,
    qc: "passed",
    export_id: null,
    hotspot: [6, 4],
    family: "crystal",
    variants: [],
    artifacts: {},
    ...overrides,
  };
}

describe("RoleStatusBadges", () => {
  it("distinguishes http-test-fixture approval from real user approval", () => {
    render(
      <RoleStatusBadges
        role={makeRole({
          approval: { approved: true, actor: "http-test-fixture" },
          locked: true,
          draft_dirty: true,
          qc: "warning",
        })}
      />
    );

    expect(screen.getByText("Fixture")).toBeTruthy();
    expect(screen.getByText("Locked")).toBeTruthy();
    expect(screen.getByText("Draft*")).toBeTruthy();
    expect(screen.getByText("Warn")).toBeTruthy();
  });

  it("shows Approved for real designer approval and QC Error for blocking qc", () => {
    render(
      <RoleStatusBadges
        role={makeRole({
          approval: { approved: true, actor: "designer" },
          qc: "blocking",
        })}
      />
    );

    expect(screen.getByText("Approved")).toBeTruthy();
    expect(screen.getByText("QC Error")).toBeTruthy();
  });
});
