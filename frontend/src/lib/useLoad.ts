"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "./api";

export type LoadState<T> =
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; message: string; notFound: boolean };

/**
 * Load data for a page and expose loading / error / not-found states.
 * `load` must be stable (wrap it in useCallback); `reload` runs it again.
 */
export function useLoad<T>(load: () => Promise<T>): [LoadState<T>, () => void] {
  const [state, setState] = useState<LoadState<T>>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    load().then(
      (data) => !cancelled && setState({ status: "ready", data }),
      (err) =>
        !cancelled &&
        setState({
          status: "error",
          message: err instanceof Error ? err.message : "Something went wrong.",
          notFound: err instanceof ApiError && err.status === 404,
        }),
    );
    return () => {
      cancelled = true;
    };
  }, [load, attempt]);

  const reload = useCallback(() => {
    setState({ status: "loading" });
    setAttempt((n) => n + 1);
  }, []);

  return [state, reload];
}
