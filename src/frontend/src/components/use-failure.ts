"use client";

import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";

import { ApiError } from "@/lib/api";

/** What to tell the reader when a request fails; a lost session goes to sign-in instead. */
export function useFailure() {
  const router = useRouter();
  const [failure, setFailure] = useState("");
  const fail = useCallback(
    (error: unknown) => {
      if (error instanceof ApiError && error.status === 401) router.replace("/login");
      else setFailure((error as Error).message);
    },
    [router],
  );
  const clear = useCallback(() => setFailure(""), []);
  return { failure, fail, clear };
}
