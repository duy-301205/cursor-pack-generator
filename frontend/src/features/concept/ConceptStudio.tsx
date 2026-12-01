import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Info, Sparkle, Trash, UploadSimple } from "@phosphor-icons/react";
import { apiRequest, formatApiErrorVi } from "../../api/client";
import { useCapabilities, useProject } from "../../api/hooks";
import type { Schemas } from "../../api/api.generated";
import { ALL_17_ROLES, ROLE_LABELS_VI } from "../../app/locale/vi";
import { useWorkspaceStore } from "../../app/store/workspaceStore";
import { AuthImage } from "../../components/AuthImage";

type AssetKind = Schemas["AssetView"]["kind"];

export function ConceptStudio() {
  const qc = useQueryClient();
  const { activeProjectId, setActiveSection, pushNotice } = useWorkspaceStore();
  const projectQuery = useProject(activeProjectId);
  const capabilitiesQuery = useCapabilities();

  const assetsQuery = useQuery({
    queryKey: ["assets", activeProjectId],
    queryFn: () =>
      apiRequest<Schemas["AssetPage"]>(`/api/v1/projects/${activeProjectId}/assets`, {
        query: { offset: 0, limit: 100 },
      }),
    enabled: Boolean(activeProjectId),
  });

  const project = projectQuery.data;
  const capabilities = capabilitiesQuery.data;
  const familyKeys = Object.keys(capabilities?.families ?? {});

  const [name, setName] = useState("");
  const [family, setFamily] = useState("crystal");
  const [description, setDescription] = useState("");
  const [paletteBody, setPaletteBody] = useState("#70d9f2");
  const [paletteShade, setPaletteShade] = useState("#337da4");
  const [paletteGlint, setPaletteGlint] = useState("#e7fbff");
  const [paletteInk, setPaletteInk] = useState("#192d48");
  const [pixelArt, setPixelArt] = useState(false);

  const [uploadKind, setUploadKind] = useState<AssetKind>("reference");
  const [uploadSlotKey, setUploadSlotKey] = useState("");
  const [planResult, setPlanResult] = useState<Record<string, unknown> | null>(null);
  const [showJsonInspector, setShowJsonInspector] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!project) return;
    const c = project.concept as Record<string, unknown>;
    setName(String(c.name ?? project.name ?? ""));
    setFamily(String(c.family ?? "crystal"));
    setDescription(String(c.description ?? ""));
    const style = (c.style as Record<string, unknown>) ?? {};
    const pal = (style.palette as Record<string, string>) ?? {};
    if (pal.body) setPaletteBody(pal.body);
    if (pal.shade) setPaletteShade(pal.shade);
    if (pal.glint) setPaletteGlint(pal.glint);
    if (pal.ink) setPaletteInk(pal.ink);
    setPixelArt(Boolean(style.pixel_art));
  }, [project]);

  if (!activeProjectId) {
    return (
      <div className="h-full flex items-center justify-center p-6 text-xs" style={{ color: "var(--text-secondary)" }}>
        Hãy chọn hoặc tạo một project trong &ldquo;Dự án&rdquo; để chỉnh sửa Concept.
      </div>
    );
  }

  if (projectQuery.isLoading) {
    return (
      <div className="h-full flex items-center justify-center text-xs" style={{ color: "var(--text-secondary)" }} aria-busy="true">
        Đang tải Concept & DesignSpec...
      </div>
    );
  }

  const handleApplyFamilyDefaults = (famId: string) => {
    setFamily(famId);
    const fam = capabilities?.families[famId];
    if (fam?.style?.palette) {
      if (fam.style.palette.body) setPaletteBody(fam.style.palette.body);
      if (fam.style.palette.shade) setPaletteShade(fam.style.palette.shade);
      if (fam.style.palette.glint) setPaletteGlint(fam.style.palette.glint);
      if (fam.style.palette.ink) setPaletteInk(fam.style.palette.ink);
      setPixelArt(Boolean(fam.style.pixel_art));
    }
  };

  const handleSaveConcept = async (runPlanner = false) => {
    if (!project) return;
    setSaving(true);
    try {
      const existingConcept = project.concept as Record<string, unknown>;
      const updatedConcept: Schemas["Concept"] = {
        schema_version: 2,
        slug: String(existingConcept.slug ?? "cursor-pack"),
        name: name.trim() || project.name,
        family,
        description,
        style: {
          ...(existingConcept.style as Record<string, unknown>),
          palette: {
            body: paletteBody,
            shade: paletteShade,
            glint: paletteGlint,
            ink: paletteInk,
          },
          pixel_art: pixelArt,
        },
        roles: (existingConcept.roles as Record<string, Record<string, unknown>>) ?? {},
        preferences: (existingConcept.preferences as Record<string, unknown>) ?? {},
        assets: (existingConcept.assets as Record<string, unknown>) ?? {},
      };

      await apiRequest(`/api/v1/projects/${project.id}`, {
        method: "PATCH",
        body: {
          version: project.version,
          name: name.trim() || project.name,
          concept: updatedConcept,
        } satisfies Schemas["Update"],
      });

      if (runPlanner) {
        const plan = await apiRequest<Record<string, unknown>>(
          `/api/v1/projects/${project.id}/plan`,
          {
            method: "POST",
            body: { roles: ALL_17_ROLES } satisfies Schemas["Selection"],
          }
        );
        setPlanResult(plan);
        pushNotice("success", "Đã lưu Concept và chạy Rule-Based Planner cho 17 role.");
      } else {
        pushNotice("success", "Đã lưu Concept.");
      }
      await qc.invalidateQueries({ queryKey: ["project", project.id] });
      await qc.invalidateQueries({ queryKey: ["projects"] });
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    } finally {
      setSaving(false);
    }
  };

  const handleUploadAsset = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    for (const file of Array.from(files)) {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("kind", uploadKind);
      if (uploadSlotKey.trim()) fd.append("key", uploadSlotKey.trim());
      fd.append("provenance", "user-import");
      try {
        await apiRequest<Schemas["AssetView"]>(`/api/v1/projects/${activeProjectId}/assets`, {
          method: "POST",
          formData: fd,
        });
        pushNotice("success", `Đã import asset "${file.name}" (${uploadKind}).`);
      } catch (err) {
        pushNotice("error", formatApiErrorVi(err));
      }
    }
    await qc.invalidateQueries({ queryKey: ["assets", activeProjectId] });
    await qc.invalidateQueries({ queryKey: ["project", activeProjectId] });
    e.target.value = "";
  };

  const handleDeleteAsset = async (assetId: string) => {
    try {
      await apiRequest(`/api/v1/projects/${activeProjectId}/assets/${assetId}`, {
        method: "DELETE",
      });
      await qc.invalidateQueries({ queryKey: ["assets", activeProjectId] });
      pushNotice("info", "Đã xóa asset.");
    } catch (err) {
      pushNotice("error", formatApiErrorVi(err));
    }
  };

  const roleOverrides = ((project?.concept as Record<string, unknown>)?.roles as Record<
    string,
    Record<string, unknown>
  >) ?? {};

  return (
    <div className="h-full grid grid-cols-1 lg:grid-cols-3 gap-3 p-3 overflow-y-auto">
      {/* Column 1: Concept & Style */}
      <section
        className="rounded-lg border p-3 space-y-3 flex flex-col"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          1. Ý tưởng & Phong cách (DesignSpec)
        </h2>

        <div
          className="p-2 rounded border text-[11px] flex items-start gap-2"
          style={{ background: "var(--status-info-bg)", borderColor: "var(--status-info)", color: "var(--text-primary)" }}
        >
          <Info size={14} className="shrink-0 mt-0.5" style={{ color: "var(--status-info)" }} aria-hidden="true" />
          <span>
            Planner hiện tại dùng <strong>rule-based</strong> ({capabilities?.description_semantics ?? "metadata-only"}).
            Mô tả tự do được lưu làm metadata; hình học sinh theo Family, Style, Palette và Motif import.
          </span>
        </div>

        <label className="flex flex-col gap-1 text-xs">
          <span>Tên Concept</span>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="h-8 px-2.5 rounded border text-xs"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          />
        </label>

        <label className="flex flex-col gap-1 text-xs">
          <span>Shape Family (từ Backend Capabilities)</span>
          <select
            value={family}
            onChange={(e) => handleApplyFamilyDefaults(e.target.value)}
            className="h-8 px-2 rounded border text-xs"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            {(familyKeys.length > 0 ? familyKeys : ["crystal", "leaf", "flowing", "pixel"]).map((k) => (
              <option key={k} value={k}>
                {k} — {capabilities?.families[k]?.style?.material ?? ""}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-1 text-xs">
          <span>Mô tả tự do (Metadata)</span>
          <textarea
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="p-2 rounded border text-xs"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          />
        </label>

        <div className="space-y-1.5">
          <span className="text-xs font-medium">Bảng màu (Style Palette)</span>
          <div className="grid grid-cols-2 gap-2">
            {(
              [
                ["Body", paletteBody, setPaletteBody],
                ["Shade", paletteShade, setPaletteShade],
                ["Glint", paletteGlint, setPaletteGlint],
                ["Ink", paletteInk, setPaletteInk],
              ] as const
            ).map(([label, val, setter]) => (
              <div
                key={label}
                className="flex items-center gap-2 text-xs p-1.5 rounded border"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
              >
                <input
                  type="color"
                  aria-label={`Chọn màu ${label}`}
                  value={/^#[0-9a-fA-F]{6}$/.test(val) ? val : "#000000"}
                  onChange={(e) => setter(e.target.value)}
                  className="w-7 h-7 rounded cursor-pointer bg-transparent border-0 shrink-0"
                />
                <div className="min-w-0 flex-1">
                  <div className="text-[11px]">{label}</div>
                  <input
                    type="text"
                    aria-label={`Mã màu hex ${label}`}
                    value={val}
                    onChange={(e) => {
                      const raw = e.target.value.trim();
                      if (/^[0-9a-fA-F]{6}$/.test(raw)) {
                        setter(`#${raw}`);
                      } else {
                        setter(raw);
                      }
                    }}
                    onBlur={() => {
                      const raw = val.trim().replace(/^#/, "");
                      if (/^[0-9a-fA-F]{3}$/.test(raw)) {
                        const expanded = raw.split("").map((c) => c + c).join("");
                        setter(`#${expanded}`);
                      } else if (/^[0-9a-fA-F]{6}$/.test(raw)) {
                        setter(`#${raw}`);
                      }
                    }}
                    placeholder="#000000"
                    maxLength={7}
                    className="w-full h-5 px-1 rounded border font-mono-tech text-[11px]"
                    style={{
                      background: "var(--surface-panel)",
                      borderColor: "var(--border-strong)",
                      color: "var(--text-primary)",
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <label className="flex items-center gap-2 text-xs cursor-pointer">
          <input
            type="checkbox"
            checked={pixelArt}
            onChange={(e) => setPixelArt(e.target.checked)}
          />
          <span>Chế độ Pixel Art (Nearest-neighbor)</span>
        </label>

        <div className="flex gap-2 pt-2 mt-auto">
          <button
            type="button"
            disabled={saving}
            onClick={() => handleSaveConcept(false)}
            className="h-8 px-3 rounded border text-xs cursor-pointer flex-1"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-strong)" }}
          >
            Lưu Concept
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={() => handleSaveConcept(true)}
            className="h-8 px-3 inline-flex items-center justify-center gap-1.5 rounded text-xs font-medium cursor-pointer flex-1"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <Sparkle size={14} aria-hidden="true" />
            <span>Lưu & Tạo Plan</span>
          </button>
        </div>
      </section>

      {/* Column 2: References & Motif Assets */}
      <section
        className="rounded-lg border p-3 space-y-3 flex flex-col"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
          2. Ảnh tham chiếu & Motif Assets
        </h2>

        <div
          className="p-2.5 rounded border space-y-2"
          style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
        >
          <div className="grid grid-cols-2 gap-2">
            <label className="flex flex-col gap-1 text-xs">
              <span>Loại Asset</span>
              <select
                value={uploadKind}
                onChange={(e) => setUploadKind(e.target.value as AssetKind)}
                className="h-7 px-2 rounded border text-xs"
                style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
              >
                <option value="reference">reference (Chỉ tham chiếu)</option>
                <option value="decorative">decorative (Motif render)</option>
                <option value="functional">functional (Hình học chính)</option>
                <option value="character-part">character-part (Raster tùy biến)</option>
                <option value="texture">texture</option>
                <option value="cover">cover</option>
              </select>
            </label>
            <label className="flex flex-col gap-1 text-xs">
              <span>Slot Key (Tùy chọn)</span>
              <input
                type="text"
                value={uploadSlotKey}
                onChange={(e) => setUploadSlotKey(e.target.value)}
                placeholder="vd: motif_main"
                className="h-7 px-2 rounded border font-mono-tech text-xs"
                style={{ background: "var(--surface-panel)", borderColor: "var(--border-strong)" }}
              />
            </label>
          </div>

          <label
            className="h-8 px-3 rounded text-xs font-medium inline-flex items-center justify-center gap-1.5 cursor-pointer w-full"
            style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
          >
            <UploadSimple size={14} aria-hidden="true" />
            <span>Import PNG / SVG</span>
            <input
              type="file"
              multiple
              accept=".png,.svg,image/png,image/svg+xml"
              onChange={handleUploadAsset}
              className="hidden"
            />
          </label>
        </div>

        <div className="flex-1 overflow-y-auto space-y-2">
          {(assetsQuery.data?.items ?? []).length === 0 ? (
            <p className="text-xs text-center py-6" style={{ color: "var(--text-muted)" }}>
              Chưa có asset nào được import.
            </p>
          ) : (
            (assetsQuery.data?.items ?? []).map((asset) => (
              <div
                key={asset.id}
                className="p-2 rounded border flex items-center gap-2.5"
                style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
              >
                <div className="w-10 h-10 rounded border shrink-0 bg-checkerboard flex items-center justify-center overflow-hidden" style={{ borderColor: "var(--border-subtle)" }}>
                  <AuthImage src={asset.preview_url} alt={asset.id} className="w-full h-full object-contain" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-1.5">
                    <span className="text-[10px] font-mono-tech uppercase px-1 rounded" style={{ background: asset.kind === "reference" ? "var(--status-info-bg)" : "var(--status-approved-bg)", color: asset.kind === "reference" ? "var(--status-info)" : "var(--status-approved)" }}>
                      {asset.kind === "reference" ? "Reference-only" : asset.kind}
                    </span>
                    <span className="text-[10px] font-mono-tech" style={{ color: "var(--text-muted)" }}>
                      {asset.info.dimensions ? `${asset.info.dimensions[0]}×${asset.info.dimensions[1]}` : asset.mime}
                    </span>
                  </div>
                  <div className="text-[11px] font-mono-tech truncate mt-0.5" style={{ color: "var(--text-secondary)" }}>
                    {asset.id}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleDeleteAsset(asset.id)}
                  aria-label={`Xóa asset ${asset.id}`}
                  className="h-7 w-7 inline-flex items-center justify-center rounded cursor-pointer"
                  style={{ color: "var(--status-error)" }}
                >
                  <Trash size={14} aria-hidden="true" />
                </button>
              </div>
            ))
          )}
        </div>
      </section>

      {/* Column 3: 17-Role Plan & Advanced JSON */}
      <section
        className="rounded-lg border p-3 space-y-3 flex flex-col"
        style={{ background: "var(--surface-panel)", borderColor: "var(--border-subtle)" }}
      >
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-secondary)" }}>
            3. Kế hoạch 17 Role
          </h2>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowJsonInspector((v) => !v)}
              className="text-[11px] underline cursor-pointer"
              style={{ color: "var(--text-secondary)" }}
            >
              {showJsonInspector ? "Ẩn JSON" : "JSON Inspector"}
            </button>
            <button
              type="button"
              onClick={() => setActiveSection("roles")}
              className="h-7 px-2.5 rounded text-xs font-medium cursor-pointer"
              style={{ background: "var(--accent-primary)", color: "var(--on-accent-primary)" }}
            >
              Sang Role Studio →
            </button>
          </div>
        </div>

        {showJsonInspector ? (
          <pre
            className="flex-1 overflow-auto p-2 rounded border font-mono-tech text-[11px]"
            style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
          >
            {JSON.stringify(planResult ?? project?.concept ?? {}, null, 2)}
          </pre>
        ) : (
          <div className="flex-1 overflow-y-auto space-y-1">
            {ALL_17_ROLES.map((roleId) => {
              const info = ROLE_LABELS_VI[roleId];
              const ov = roleOverrides[roleId] ?? {};
              return (
                <div
                  key={roleId}
                  className="px-2 py-1.5 rounded border flex items-center justify-between gap-2 text-xs"
                  style={{ background: "var(--surface-elevated)", borderColor: "var(--border-subtle)" }}
                >
                  <div className="min-w-0">
                    <div className="font-mono-tech font-medium truncate">{roleId}</div>
                    <div className="text-[11px] truncate" style={{ color: "var(--text-secondary)" }}>
                      {info?.label}
                    </div>
                  </div>
                  <div className="text-[11px] font-mono-tech shrink-0" style={{ color: "var(--text-muted)" }}>
                    {String(ov.family ?? family)} · {String(ov.strategy ?? "procedural")}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
