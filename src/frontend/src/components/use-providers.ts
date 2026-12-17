"use client";

import { useCallback, useEffect, useState } from "react";

import { ask } from "@/lib/ask";
import { api } from "@/lib/api";

import { useFailure } from "./use-failure";

/** The API declares these as free-form objects, so they cannot be generated. */
export type Provider = {
  id: string;
  name: string;
  base_url: string;
  default_model: string;
  is_default: boolean;
  has_api_key: boolean;
  skip_tls_verify: boolean;
};
export type NewProvider = Pick<Provider, "name" | "base_url" | "default_model" | "skip_tls_verify"> & {
  api_key?: string;
};
type Tested = { status: string; detail?: string; models?: string[] };

const AT = "admin/llm-providers";
const outcome = ({ status, detail, models = [] }: Tested) =>
  status === "ok" ? `Connected, ${models.length} models` : `Failed: ${detail}`;

export function useProviders() {
  const [providers, setProviders] = useState<Provider[]>();
  const [tests, setTests] = useState<ReadonlyMap<string, string>>(new Map());
  const { failure, fail, clear } = useFailure();

  const load = useCallback(() => api<Provider[]>(AT).then(setProviders, fail), [fail]);
  useEffect(() => {
    void load();
  }, [load]);

  /** A change, then the list as the server now has it. Says whether it was accepted. */
  async function change(path: string, method: string, body?: NewProvider) {
    clear();
    try {
      await api(path, method, body);
    } catch (error) {
      fail(error);
      return false;
    }
    await load();
    return true;
  }

  const say = (id: string, words: string) => setTests((all) => new Map(all).set(id, words));

  return {
    providers,
    tests,
    failure,
    add: (values: NewProvider) => change(AT, "POST", values),
    save: (provider: Provider, values: NewProvider) => change(`${AT}/${provider.id}`, "PATCH", values),
    useByDefault: (provider: Provider) => change(`${AT}/${provider.id}/set-default`, "POST"),
    remove: (provider: Provider) => {
      void ask(`Delete the provider ${provider.name}?`, "Delete").then((yes) => {
        if (yes) void change(`${AT}/${provider.id}`, "DELETE");
      });
    },
    test: (provider: Provider) => {
      say(provider.id, "Testing…");
      api<Tested>(`${AT}/${provider.id}/test`, "POST").then(
        (result) => say(provider.id, outcome(result)),
        (error) => say(provider.id, `Failed: ${(error as Error).message}`),
      );
    },
  };
}
