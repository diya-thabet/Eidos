"use client";

import { useState } from "react";

import { useFailure } from "./use-failure";

/** One thing the reader asks for: under way, answered, or refused. */
export function useAction<T>() {
  const [result, setResult] = useState<T>();
  const [busy, setBusy] = useState(false);
  const { failure, fail, clear } = useFailure();

  async function run(request: () => Promise<T>) {
    setBusy(true);
    setResult(undefined);
    clear();
    try {
      setResult(await request());
    } catch (error) {
      fail(error);
    } finally {
      setBusy(false);
    }
  }

  return { result, busy, failure, run };
}
