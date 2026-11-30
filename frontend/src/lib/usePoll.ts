"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "./api";

export type PollState<T> = { data: T | null; error: string | null; notFound: boolean; loading: boolean };

/**
 * Load data now and refresh it every `ms` while the tab is visible, without flashing a loading
 * state on each refresh. `load` must be stable (useCallback). `refresh` fetches immediately.
 */
export function usePoll<T>(load: (() => Promise<T>) | null, ms: number): [PollState<T>, () => void, (update: (d: T) => T) => void] {
  const [state, setState] = useState<PollState<T>>({ data: null, error: null, notFound: false, loading: !!load });
  const [tick, setTick] = useState(0);

  // A new source (e.g. another conversation) starts fresh.
  // (Wrapped in arrows: useState and its setter would otherwise *call* a function argument.)
  const [source, setSource] = useState(() => load);
  if (source !== load) {
    setSource(() => load);
    setState({ data: null, error: null, notFound: false, loading: !!load });
  }

  useEffect(() => {
    if (!load) return;
    let cancelled = false;
    load().then(
      (data) => !cancelled && setState({ data, error: null, notFound: false, loading: false }),
      (err) =>
        !cancelled &&
        setState((s) => ({
          data: s.data,
          error: err instanceof Error ? err.message : "Something went wrong.",
          notFound: err instanceof ApiError && err.status === 404,
          loading: false,
        })),
    );
    return () => {
      cancelled = true;
    };
  }, [load, tick]);

  useEffect(() => {
    if (!load) return;
    const id = setInterval(() => {
      if (document.visibilityState === "visible") setTick((t) => t + 1);
    }, ms);
    return () => clearInterval(id);
  }, [load, ms]);

  const refresh = useCallback(() => setTick((t) => t + 1), []);
  const mutate = useCallback((update: (d: T) => T) => setState((s) => (s.data === null ? s : { ...s, data: update(s.data) })), []);
  return [state, refresh, mutate];
}
