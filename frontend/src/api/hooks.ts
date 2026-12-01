import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiRequest, fetchAuthenticatedBlob, getRuntimeConfig } from "./client";
import type { Schemas } from "./api.generated";

export interface CapabilitiesResponse {
  api_version: string;
  description_semantics: string;
  families: Record<
    string,
    {
      id: string;
      geometry: string;
      style: {
        palette: Record<string, string>;
        material: string;
        shape_language: string;
        pixel_art: boolean;
      };
      roles: string[];
      variants: string[];
      strategies: string[];
      motif_types: string[];
      anchors: string[];
      animation_capabilities: string[];
      fallback: string[];
    }
  >;
  roles: Record<string, unknown>;
  style_capabilities: Record<string, unknown>;
  fallback: Record<string, unknown>;
  reference_analysis: Record<string, unknown>;
  animation: {
    behaviors: Record<
      string,
      {
        channels: string[];
        parameters: Record<
          string,
          {
            default?: number | string | boolean;
            minimum?: number;
            maximum?: number;
            step?: number;
            unit?: string;
            enum?: string[];
            type?: string;
            description?: string;
          }
        >;
        layer_types?: string[];
        loop?: string;
        constraints?: string;
        seed?: string;
      }
    >;
    presets?: Record<string, unknown>;
    default_profile?: Record<string, unknown>;
  };
}

export function useAuthBlobUrl(url: string | null | undefined, cacheBust?: string | number): {
  blobUrl: string | null;
  loading: boolean;
  error: boolean;
} {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const { token, baseUrl } = getRuntimeConfig();

  useEffect(() => {
    if (!url || !token) {
      setBlobUrl(null);
      setLoading(false);
      setError(false);
      return;
    }

    const ctrl = new AbortController();
    let currentObjUrl: string | null = null;
    setLoading(true);
    setError(false);

    fetchAuthenticatedBlob(url, ctrl.signal)
      .then((blob) => {
        if (ctrl.signal.aborted) return;
        currentObjUrl = URL.createObjectURL(blob);
        setBlobUrl(currentObjUrl);
        setLoading(false);
      })
      .catch(() => {
        if (ctrl.signal.aborted) return;
        setBlobUrl(null);
        setError(true);
        setLoading(false);
      });

    return () => {
      ctrl.abort();
      if (currentObjUrl) {
        URL.revokeObjectURL(currentObjUrl);
      }
    };
  }, [url, token, baseUrl, cacheBust]);

  return { blobUrl, loading, error };
}

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () =>
      apiRequest<{ status: string; runtime: string; api_version: string; engine_version: string }>(
        "/health",
        { auth: false }
      ),
    refetchInterval: 15000,
    retry: 1,
  });
}

export function useReady() {
  const { token } = getRuntimeConfig();
  return useQuery({
    queryKey: ["ready", token],
    queryFn: () => apiRequest<{ ready: boolean; schema_version: number }>("/ready"),
    enabled: Boolean(token),
    retry: 1,
  });
}

export function useCapabilities() {
  const { token } = getRuntimeConfig();
  return useQuery({
    queryKey: ["capabilities", token],
    queryFn: () => apiRequest<CapabilitiesResponse>("/api/v1/capabilities"),
    enabled: Boolean(token),
    staleTime: 60000,
  });
}

export function useProjects(offset = 0, limit = 50) {
  const { token } = getRuntimeConfig();
  return useQuery({
    queryKey: ["projects", offset, limit, token],
    queryFn: () =>
      apiRequest<Schemas["ProjectPage"]>("/api/v1/projects", { query: { offset, limit } }),
    enabled: Boolean(token),
  });
}

export function useProject(projectId: string | null) {
  const { token } = getRuntimeConfig();
  return useQuery({
    queryKey: ["project", projectId, token],
    queryFn: () => apiRequest<Schemas["ProjectView"]>(`/api/v1/projects/${projectId}`),
    enabled: Boolean(token && projectId),
  });
}

export function useProjectSummary(projectId: string | null) {
  const { token } = getRuntimeConfig();
  return useQuery({
    queryKey: ["project-summary", projectId, token],
    queryFn: () => apiRequest<Schemas["Summary"]>(`/api/v1/projects/${projectId}/summary`),
    enabled: Boolean(token && projectId),
  });
}

export function useRoles(projectId: string | null) {
  const { token } = getRuntimeConfig();
  return useQuery({
    queryKey: ["roles", projectId, token],
    queryFn: () => apiRequest<Array<Schemas["RoleView"]>>(`/api/v1/projects/${projectId}/roles`),
    enabled: Boolean(token && projectId),
  });
}

export function useProjectJobs(projectId: string | null) {
  const { token } = getRuntimeConfig();
  return useQuery({
    queryKey: ["jobs", projectId, token],
    queryFn: () =>
      apiRequest<Schemas["JobPage"]>(`/api/v1/projects/${projectId}/jobs`, {
        query: { offset: 0, limit: 20 },
      }),
    enabled: Boolean(token && projectId),
    refetchInterval: (q) => {
      const items = q.state.data?.items ?? [];
      return items.some((j) => j.state === "queued" || j.state === "running") ? 400 : 5000;
    },
  });
}

export function useJobPolling(projectId: string | null, jobId: string | null) {
  const qc = useQueryClient();
  const { token } = getRuntimeConfig();
  const query = useQuery({
    queryKey: ["job", projectId, jobId, token],
    queryFn: () => apiRequest<Schemas["Job"]>(`/api/v1/projects/${projectId}/jobs/${jobId}`),
    enabled: Boolean(token && projectId && jobId),
    refetchInterval: (q) => {
      const st = q.state.data?.state;
      if (st === "succeeded" || st === "failed" || st === "canceled") return false;
      return 350;
    },
  });

  useEffect(() => {
    const st = query.data?.state;
    if (st === "succeeded" || st === "failed" || st === "canceled") {
      if (projectId) {
        qc.invalidateQueries({ queryKey: ["roles", projectId] });
        qc.invalidateQueries({ queryKey: ["project-summary", projectId] });
        qc.invalidateQueries({ queryKey: ["project", projectId] });
        qc.invalidateQueries({ queryKey: ["jobs", projectId] });
        qc.invalidateQueries({ queryKey: ["qc-list", projectId] });
        qc.invalidateQueries({ queryKey: ["exports", projectId] });
      }
    }
  }, [query.data?.state, projectId, qc]);

  return query;
}
