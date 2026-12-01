export interface AnimationSpecBuildInput {
  role: string;
  baseRevision: string;
  frameCount: number;
  jiffiesPerStep: number;
  loopMode: "repeat" | "pingpong";
  behavior: string;
  preset?: string;
  presetTracks?: Array<{ behavior: string; parameters: Record<string, unknown> }>;
  parameters: Record<string, unknown>;
  speed?: number;
  phaseOffset?: number;
  existingSpec?: Record<string, unknown> | null;
  sequence?: number[];
  rates?: number[];
}

function defaultDecorationForRole(role: string): Record<string, unknown> {
  const [cx, cy] = role === "busy" ? [24, 12] : [36, 13];
  return {
    id: "facet",
    center: [cx, cy],
    shapes: [
      {
        kind: "polygon",
        points: [
          [cx, cy - 3],
          [cx + 3, cy],
          [cx, cy + 3],
          [cx - 3, cy],
        ],
        color: "shade",
        width: 1,
      },
      {
        kind: "polygon",
        points: [
          [cx - 1, cy - 2],
          [cx + 1, cy],
          [cx - 1, cy + 2],
          [cx - 2, cy],
        ],
        color: "glint",
        width: 1,
      },
    ],
  };
}

export function buildAnimationSpec(input: AnimationSpecBuildInput): Record<string, unknown> {
  const frames = Math.max(1, Math.min(60, Math.round(input.frameCount)));
  const jiffiesPerStep = Math.max(1, Math.min(60, Math.round(input.jiffiesPerStep)));
  const stepsCount = input.sequence?.length ?? frames;
  const durationJiffies = input.rates
    ? input.rates.reduce((a, b) => a + b, 0)
    : stepsCount * jiffiesPerStep;

  const existing = input.existingSpec ?? null;
  const existingDecorations = Array.isArray(existing?.decorations)
    ? (existing.decorations as Array<Record<string, unknown>>)
    : null;

  const decorations =
    existingDecorations && existingDecorations.length > 0
      ? existingDecorations
      : [defaultDecorationForRole(input.role)];

  const targetLayerId = String(decorations[0]?.id ?? "facet");

  const trackList =
    input.preset && input.presetTracks && input.presetTracks.length > 0
      ? input.presetTracks.map((t) => ({
          behavior: t.behavior,
          parameters: t.parameters,
        }))
      : [
          {
            behavior: input.behavior,
            parameters: input.parameters,
            ...(input.speed !== undefined && input.speed !== 1 ? { speed: input.speed } : {}),
            ...(input.phaseOffset !== undefined && input.phaseOffset !== 0
              ? { phase_offset: input.phaseOffset }
              : {}),
          },
        ];

  const sampling: Record<string, unknown> = { frames };
  if (input.sequence && input.sequence.length > 0) {
    sampling.sequence = input.sequence;
  }
  if (input.rates && input.rates.length > 0) {
    sampling.rates = input.rates;
  }

  return {
    schema_version: 1,
    id: `${input.role}-${input.preset || input.behavior}`,
    role: input.role,
    base_revision: input.baseRevision || "r1",
    duration_jiffies: Math.max(1, Math.min(1800, durationJiffies)),
    loop: input.loopMode,
    profile: "dword48",
    sampling,
    functional_layers: Array.isArray(existing?.functional_layers)
      ? existing.functional_layers
      : ["functional"],
    constraints:
      existing?.constraints && typeof existing.constraints === "object"
        ? existing.constraints
        : { protected_radius: 2, allow_hold: true },
    decorations,
    tracks: {
      [targetLayerId]: trackList,
    },
    hidden_layers: ["motion"],
  };
}
