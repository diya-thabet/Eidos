"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";

import { useFailure } from "./use-failure";

/** What the API holds at `path`; nothing while it is on its way or when there is no path yet. */
export function useLoad<T>(path: string | undefined) {
  const [loaded, setLoaded] = useState<{ path: string; data: T }>();
  const { failure, fail } = useFailure();

  useEffect(() => {
    if (path) api<T>(path).then((data) => setLoaded({ path, data }), fail);
  }, [path, fail]);

  // an answer for an earlier path is not shown under the new one
  return { data: loaded && loaded.path === path ? loaded.data : undefined, failure };
}
