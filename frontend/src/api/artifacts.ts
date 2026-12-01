import type { Schemas } from "./api.generated";

export function getRolePngArtifactUrl(role: Schemas["RoleView"] | undefined): string | null {
  if (!role?.artifacts) return null;
  const entries = Object.entries(role.artifacts);
  const exactRolePng = entries.find(
    ([k]) => k.endsWith(`-${role.role}-48.png`) || k === `${role.role}-48.png`
  );
  if (exactRolePng) return exactRolePng[1];

  const previewPng = entries.find(([k]) => k.endsWith("-preview.png"));
  if (previewPng) return previewPng[1];

  const anyMainPng = entries.find(
    ([k]) =>
      k.endsWith(".png") &&
      !k.startsWith("comparison-") &&
      !k.startsWith("hotspots-") &&
      !k.includes("mask") &&
      !k.startsWith("silhouette-")
  );
  return anyMainPng ? anyMainPng[1] : null;
}

export function getRoleAniArtifactUrl(role: Schemas["RoleView"] | undefined): string | null {
  if (!role?.artifacts) return null;
  const aniEntry = Object.entries(role.artifacts).find(([k]) => k.endsWith(".ani"));
  return aniEntry ? aniEntry[1] : null;
}
