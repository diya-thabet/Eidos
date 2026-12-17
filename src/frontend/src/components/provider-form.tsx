"use client";

import type { FormEvent } from "react";

import { card, field, primary } from "./ui";
import type { NewProvider, Provider } from "./use-providers";

/** An empty key box means "no new key", so it is left out: sent empty, it would erase the stored one. */
function read(form: HTMLFormElement): NewProvider {
  const values = new FormData(form);
  const text = (name: string) => String(values.get(name) ?? "");
  const key = text("api_key");
  return {
    name: text("name"),
    base_url: text("base_url"),
    default_model: text("default_model"),
    skip_tls_verify: values.has("skip_tls_verify"),
    ...(key && { api_key: key }),
  };
}

function StoredKeyHelp({ provider }: { provider: Provider }) {
  return (
    <p className="text-sm opacity-80 sm:col-span-2">
      <span>{provider.has_api_key ? "A key is stored. Leave empty to keep it." : "No key is stored."}</span>{" "}
      <span>Changing the address removes the stored key: enter it again.</span>
    </p>
  );
}

type Props = {
  provider?: Provider;
  label: string;
  action: string;
  onSubmit: (values: NewProvider) => Promise<boolean>;
};

/** Adds a provider, or changes the one given. */
export function ProviderForm({ provider, label, action, onSubmit }: Props) {
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    // a refused provider stays in the form to be corrected; an accepted one leaves no key behind
    if (await onSubmit(read(form))) form.reset();
  }

  return (
    <form aria-label={label} onSubmit={submit} className={`${card} grid gap-3 sm:grid-cols-2`}>
      <label className="flex flex-col gap-1">
        Name
        <input className={field} name="name" placeholder="Local model" defaultValue={provider?.name} required />
      </label>
      <label className="flex flex-col gap-1">
        Base URL
        <input className={field} name="base_url" type="url" placeholder="http://localhost:11434/v1" defaultValue={provider?.base_url} required />
      </label>
      <label className="flex flex-col gap-1">
        API key
        <input className={field} name="api_key" type="password" autoComplete="new-password" />
      </label>
      <label className="flex flex-col gap-1">
        Default model
        <input className={field} name="default_model" placeholder="llama3" defaultValue={provider?.default_model} />
      </label>
      {provider && <StoredKeyHelp provider={provider} />}
      <label className="flex items-center gap-2 sm:col-span-2">
        <input type="checkbox" name="skip_tls_verify" defaultChecked={provider?.skip_tls_verify} />
        Do not check the server&apos;s certificate (unsafe)
      </label>
      <button className={`${primary} sm:col-span-2 sm:justify-self-start`}>{action}</button>
    </form>
  );
}
