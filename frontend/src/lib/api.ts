"use client";

// One way to call the backend from the app. The session lives in httpOnly cookies set by the
// backend (page scripts can't read them); the browser sends them automatically. When the short
// session runs out, this renews it once from the refresh cookie, then retries the request.

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

let refreshing: Promise<boolean> | null = null;

/** One refresh at a time, shared by every request that hit an expired session. */
function refreshSession(): Promise<boolean> {
  refreshing ??= fetch("/api/v1/auth/refresh", { method: "POST" })
    .then((res) => res.ok)
    .catch(() => false)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

export async function api<T = unknown>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init;
  const send = () =>
    fetch(`/api/v1${path}`, {
      ...rest,
      headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...headers },
      body: json !== undefined ? JSON.stringify(json) : rest.body,
    });

  let res: Response;
  try {
    res = await send();
    if (res.status === 401 && (await refreshSession())) res = await send();
  } catch {
    throw new ApiError(0, "Can't reach Forr right now. Check your connection and try again.");
  }

  if (res.status === 401) {
    const next = encodeURIComponent(window.location.pathname + window.location.search);
    // A full page load on purpose: it also drops any state left from the expired session.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign(`/login?next=${next}`);
    throw new ApiError(401, "Your session has ended. Please log in again.");
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const message =
      typeof data?.detail === "string" ? data.detail : Array.isArray(data?.detail) ? "Please check the form and try again." : "Something went wrong. Please try again.";
    throw new ApiError(res.status, message);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

/** Log out: the backend clears the session cookies. */
export async function logout(): Promise<void> {
  await fetch("/api/v1/auth/logout", { method: "POST" }).catch(() => undefined);
}

export const errorText = (err: unknown) => (err instanceof Error ? err.message : "Something went wrong. Please try again.");
