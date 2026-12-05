/**
 * Fetch wrapper for the Prometheus API with auth header injection
 * and a single refresh-and-retry attempt on 401.
 */
import { clearTokens, getAccessToken, getRefreshToken, saveTokens } from "@/lib/auth";
import type { AnalyticsOverview, ApiErrorBody, MemoryEntry, MemoryEntryWithScore, Mission, MissionDetail, TokenPair, User } from "@/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  retry = true
): Promise<T> {
  const token = getAccessToken();
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && !(options.body instanceof URLSearchParams)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });

  if (response.status === 401 && retry && getRefreshToken()) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      return request<T>(path, options, false);
    }
    clearTokens();
  }

  if (!response.ok) {
    const body = (await response.json().catch(() => ({ detail: response.statusText }))) as ApiErrorBody;
    throw new ApiError(response.status, body.detail ?? "Request failed.");
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

async function tryRefresh(): Promise<boolean> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;

  try {
    const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!response.ok) return false;

    const { access_token } = await response.json();
    saveTokens(access_token, refreshToken);
    return true;
  } catch {
    return false;
  }
}

export const api = {
  async login(email: string, password: string): Promise<TokenPair> {
    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    return request<TokenPair>("/auth/login", { method: "POST", body: form });
  },

  async register(email: string, fullName: string, password: string): Promise<User> {
    return request<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, full_name: fullName, password }),
    });
  },

  async me(): Promise<User> {
    return request<User>("/users/me");
  },

  async createMission(objective: string): Promise<Mission> {
    return request<Mission>("/missions", {
      method: "POST",
      body: JSON.stringify({ objective }),
    });
  },

  async listMissions(): Promise<Mission[]> {
    return request<Mission[]>("/missions");
  },

  async getMission(id: string): Promise<MissionDetail> {
    return request<MissionDetail>(`/missions/${id}`);
  },

  async listMemory(): Promise<MemoryEntry[]> {
    return request<MemoryEntry[]>("/memory");
  },

  async searchMemory(query: string): Promise<MemoryEntryWithScore[]> {
    return request<MemoryEntryWithScore[]>(`/memory/search?q=${encodeURIComponent(query)}`);
  },

  async downloadArtifact(missionId: string, artifactId: string, filename: string): Promise<void> {
    const token = getAccessToken();
    const response = await fetch(
      `${API_BASE_URL}/missions/${missionId}/artifacts/${artifactId}/download`,
      { headers: token ? { Authorization: `Bearer ${token}` } : {} }
    );
    if (!response.ok) {
      throw new ApiError(response.status, "Could not download artifact.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  async getAnalyticsOverview(): Promise<AnalyticsOverview> {
    return request<AnalyticsOverview>("/analytics/overview");
  },
};

/** Builds a ws(s):// URL for live mission updates, carrying the access
 * token as a query param since browsers can't set custom headers on a
 * WebSocket handshake. */
export function missionWebSocketUrl(missionId: string): string {
  const token = getAccessToken();
  const wsBase = API_BASE_URL.replace(/^http/, "ws");
  return `${wsBase}/ws/missions/${missionId}?token=${encodeURIComponent(token ?? "")}`;
}
