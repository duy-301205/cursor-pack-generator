import type { Schemas } from "./api.generated";

export interface RuntimeConfig {
  baseUrl: string;
  token: string;
}

declare global {
  interface Window {
    __CURSOR_RUNTIME__?: Partial<RuntimeConfig>;
  }
}

const SESSION_URL_KEY = "cpg_runtime_url";
const SESSION_TOKEN_KEY = "cpg_runtime_token";

export function getRuntimeConfig(): RuntimeConfig {
  const injected = window.__CURSOR_RUNTIME__;
  const sameOriginUrl =
    typeof window !== "undefined" &&
    window.location.port !== "5173" &&
    (window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost")
      ? window.location.origin
      : null;
  const baseUrl =
    injected?.baseUrl ||
    sessionStorage.getItem(SESSION_URL_KEY) ||
    sameOriginUrl ||
    "http://127.0.0.1:8765";
  const token =
    injected?.token ||
    sessionStorage.getItem(SESSION_TOKEN_KEY) ||
    "";
  return { baseUrl: baseUrl.replace(/\/+$/, ""), token };
}

export async function bootstrapLocalSession(): Promise<boolean> {
  if (typeof window === "undefined") return false;
  if (window.location.port === "5173") return false;
  try {
    const res = await fetch(`${window.location.origin}/local-auth/bootstrap`, {
      method: "POST",
      credentials: "same-origin",
    });
    if (!res.ok) return false;
    const data = (await res.json()) as { token?: string };
    if (data.token) {
      setRuntimeConfig({ baseUrl: window.location.origin, token: data.token });
      return true;
    }
  } catch {
    return false;
  }
  return false;
}

export function setRuntimeConfig(cfg: RuntimeConfig): void {
  sessionStorage.setItem(SESSION_URL_KEY, cfg.baseUrl.replace(/\/+$/, ""));
  sessionStorage.setItem(SESSION_TOKEN_KEY, cfg.token.trim());
}

export function clearRuntimeToken(): void {
  sessionStorage.removeItem(SESSION_TOKEN_KEY);
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;
  readonly retryable: boolean;
  readonly requestId: string;

  constructor(status: number, problem: Partial<Schemas["Problem"]>, fallbackMessage: string) {
    super(problem.message || fallbackMessage);
    this.name = "ApiError";
    this.status = status;
    this.code = problem.code || `http_${status}`;
    this.details = problem.details || {};
    this.retryable = Boolean(problem.retryable);
    this.requestId = problem.request_id || "";
  }
}

export function formatApiErrorVi(err: unknown): string {
  if (err instanceof ApiError) {
    switch (err.code) {
      case "invalid_session":
        return "Phiên làm việc hoặc Bearer Token không hợp lệ. Vui lòng kiểm tra kết nối Backend.";
      case "untrusted_origin":
      case "untrusted_host":
        return "Origin hoặc Host không được phép truy cập Backend loopback.";
      case "role_locked":
        return "Role này đang bị khóa. Hãy mở khóa trước khi chỉnh sửa hoặc ghi đè.";
      case "revision_conflict":
        return "Dữ liệu đã thay đổi ở phiên bản mới hơn (xung đột revision). Vui lòng tải lại.";
      case "idempotency_conflict":
        return "Yêu cầu bị trùng Idempotency-Key với payload khác.";
      case "stale_qc":
        return "Kết quả QC đã cũ sau chỉnh sửa. Vui lòng chạy lại QC.";
      case "payload_too_large":
        return "Tệp tải lên vượt quá giới hạn dung lượng cho phép.";
      default:
        return `${err.message}${err.requestId ? ` (Mã tra cứu: ${err.requestId})` : ""}`;
    }
  }
  if (err instanceof TypeError) {
    return "Mất kết nối tới Backend local. Hãy chạy lại Start-Cursor-Generator.bat.";
  }
  return err instanceof Error ? err.message : "Đã xảy ra lỗi không xác định.";
}

export function newIdempotencyKey(): string {
  return typeof crypto !== "undefined" && crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function buildUrl(path: string, query?: Record<string, string | number | boolean | undefined | null>): string {
  const { baseUrl } = getRuntimeConfig();
  const normalized = path.startsWith("http") ? path : `${baseUrl}${path.startsWith("/") ? "" : "/"}${path}`;
  if (!query) return normalized;
  const u = new URL(normalized);
  for (const [k, v] of Object.entries(query)) {
    if (v !== undefined && v !== null && v !== "") {
      u.searchParams.set(k, String(v));
    }
  }
  return u.toString();
}

export async function apiRequest<T>(
  path: string,
  options: {
    method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
    query?: Record<string, string | number | boolean | undefined | null>;
    body?: unknown;
    formData?: FormData;
    idempotencyKey?: string;
    auth?: boolean;
    signal?: AbortSignal;
  } = {}
): Promise<T> {
  const { token } = getRuntimeConfig();
  const headers = new Headers();
  if (options.auth !== false && token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.idempotencyKey) {
    headers.set("Idempotency-Key", options.idempotencyKey);
  }

  let bodyInit: BodyInit | undefined;
  if (options.formData) {
    bodyInit = options.formData;
  } else if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
    bodyInit = JSON.stringify(options.body);
  }

  const res = await fetch(buildUrl(path, options.query), {
    method: options.method || "GET",
    headers,
    body: bodyInit,
    signal: options.signal,
  });

  if (!res.ok) {
    let problem: Partial<Schemas["Problem"]> = {};
    try {
      problem = (await res.json()) as Partial<Schemas["Problem"]>;
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(res.status, problem, res.statusText || "Request failed");
  }

  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    return (await res.json()) as T;
  }
  return (await res.blob()) as unknown as T;
}

export async function fetchAuthenticatedBlob(path: string, signal?: AbortSignal): Promise<Blob> {
  const { token } = getRuntimeConfig();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(buildUrl(path), { headers, signal });
  if (!res.ok) {
    let problem: Partial<Schemas["Problem"]> = {};
    try {
      problem = (await res.json()) as Partial<Schemas["Problem"]>;
    } catch {
      // ignore
    }
    throw new ApiError(res.status, problem, "Không thể tải artifact nhị phân");
  }
  return await res.blob();
}
