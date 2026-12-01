import { describe, expect, it } from "vitest";
import { buildAnimationSpec } from "./animationSpecBuilder";

describe("buildAnimationSpec", () => {
  it("builds valid AnimationSpec v1 for busy, working, and link", () => {
    for (const role of ["busy", "working", "link"]) {
      const spec = buildAnimationSpec({
        role,
        baseRevision: "rev-123",
        frameCount: 12,
        jiffiesPerStep: 6,
        loopMode: "repeat",
        behavior: "orbit",
        parameters: { radius_x: 2, radius_y: 2, direction: 1 },
      });

      expect(spec.schema_version).toBe(1);
      expect(spec.role).toBe(role);
      expect(spec.base_revision).toBe("rev-123");
      expect(spec.duration_jiffies).toBe(72);
      expect(spec.profile).toBe("dword48");
      expect((spec.sampling as Record<string, unknown>).frames).toBe(12);
      expect(Array.isArray(spec.decorations)).toBe(true);
      expect((spec.decorations as unknown[]).length).toBeGreaterThan(0);
      expect((spec.tracks as Record<string, unknown>).facet).toBeDefined();
    }
  });

  it("supports non-12 frame counts, variable sequence/rates, and pingpong loop", () => {
    const spec = buildAnimationSpec({
      role: "busy",
      baseRevision: "rev-abc",
      frameCount: 6,
      jiffiesPerStep: 4,
      loopMode: "pingpong",
      behavior: "pulse",
      parameters: { scale: 0.2, fade: 0.25 },
      sequence: [2, 0, 1, 3, 5, 4],
      rates: [4, 8, 4, 8, 4, 12],
      speed: 1.5,
      phaseOffset: 0.25,
    });

    expect(spec.loop).toBe("pingpong");
    expect(spec.duration_jiffies).toBe(40);
    const sampling = spec.sampling as Record<string, unknown>;
    expect(sampling.frames).toBe(6);
    expect(sampling.sequence).toEqual([2, 0, 1, 3, 5, 4]);
    expect(sampling.rates).toEqual([4, 8, 4, 8, 4, 12]);
    const track = ((spec.tracks as Record<string, unknown>).facet as Array<Record<string, unknown>>)[0]!;
    expect(track.speed).toBe(1.5);
    expect(track.phase_offset).toBe(0.25);
  });
});
