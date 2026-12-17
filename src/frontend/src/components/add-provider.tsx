"use client";

import type { FormEvent } from "react";

import { card, field, primary } from "./ui";
import type { NewProvider } from "./use-providers";

function read(form: HTMLFormElement): NewProvider {
  const values = new FormData(form);
  const text = (name: string) => String(values.get(name) ?? "");
  return {
    name: text("name"),
    base_url: text("base_url"),
    api_key: text("api_key"),
    default_model: text("default_model"),
    skip_tls_verify: values.has("skip_tls_verify"),
  };
}

export function AddProvider({ onAdd }: { onAdd: (provider: NewProvider) => Promise<boolean> }) {
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    // a refused provider stays in the form to be corrected; an accepted one leaves no key behind
    if (await onAdd(read(form))) form.reset();
  }

  return (
    <form onSubmit={submit} className={`${card} grid gap-3 sm:grid-cols-2`}>
      <label className="flex flex-col gap-1">
        Name
        <input className={field} name="name" required />
      </label>
      <label className="flex flex-col gap-1">
        Base URL
        <input className={field} name="base_url" type="url" required />
      </label>
      <label className="flex flex-col gap-1">
        API key
        <input className={field} name="api_key" type="password" autoComplete="new-password" />
      </label>
      <label className="flex flex-col gap-1">
        Default model
        <input className={field} name="default_model" />
      </label>
      <label className="flex items-center gap-2 sm:col-span-2">
        <input type="checkbox" name="skip_tls_verify" />
        Do not check the server&apos;s certificate (unsafe)
      </label>
      <button className={`${primary} sm:col-span-2 sm:justify-self-start`}>Add provider</button>
    </form>
  );
}
