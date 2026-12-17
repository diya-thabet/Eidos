"use client";

import { useEffect, useState } from "react";

import type { Analysis, Summary } from "@/lib/analyses";
import { api } from "@/lib/api";

import { useFailure } from "./use-failure";

/** One analysis of one snapshot, once all of its answers are in. */
export function useAnalysis(at: string | undefined, analysis: Analysis) {
  const [loaded, setLoaded] = useState<{ of: string; summary: Summary }>();
  const { failure, fail } = useFailure();
  const of = at && `${at}/${analysis.view}`;

  useEffect(() => {
    if (!of) return;
    Promise.all(analysis.paths.map((path) => api(`${at}/${path}`))).then(
      (answers) => setLoaded({ of, summary: analysis.describe(answers) }),
      fail,
    );
  }, [at, of, analysis, fail]);

  // the tables of another analysis are never shown under this one's name
  return { summary: loaded && loaded.of === of ? loaded.summary : undefined, failure };
}
