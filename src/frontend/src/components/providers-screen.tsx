"use client";

import Link from "next/link";
import { useState } from "react";

import { EmptyState, Loading } from "./kit";
import { ProviderForm } from "./provider-form";
import { TestPrompt } from "./test-prompt";
import { card, enter, problem, secondary } from "./ui";
import { type Provider, useProviders } from "./use-providers";

type Actions = Pick<ReturnType<typeof useProviders>, "test" | "save" | "useByDefault" | "remove">;

function Row({ provider, tested, actions }: { provider: Provider; tested?: string; actions: Actions }) {
  const { name } = provider;
  const [editing, setEditing] = useState(false);
  return (
    <li className={`${card} ${enter} flex flex-col gap-2`}>
      <h2 className="font-semibold break-all">{name}</h2>
      <p className="text-sm break-all text-muted">
        {provider.base_url} · {provider.default_model || "no default model"} ·{" "}
        {provider.has_api_key ? "key stored" : "no key"}
        {provider.skip_tls_verify && " · certificate not checked"}
        {provider.is_default && " · default"}
      </p>
      <div className="flex flex-wrap gap-3">
        <button className={secondary} onClick={() => actions.test(provider)} aria-label={`Test ${name}`}>
          Test
        </button>
        {!provider.is_default && (
          <button
            className={secondary}
            onClick={() => void actions.useByDefault(provider)}
            aria-label={`Use by default: ${name}`}
          >
            Use by default
          </button>
        )}
        <button
          className={secondary}
          onClick={() => setEditing(!editing)}
          aria-expanded={editing}
          aria-label={`Edit ${name}`}
        >
          Edit
        </button>
        <button className={secondary} onClick={() => actions.remove(provider)} aria-label={`Delete ${name}`}>
          Delete
        </button>
      </div>
      {editing && (
        <ProviderForm
          provider={provider}
          label={`Edit ${name}`}
          action="Save"
          onSubmit={async (values) => {
            const saved = await actions.save(provider, values);
            if (saved) setEditing(false);
            return saved;
          }}
        />
      )}
      <TestPrompt provider={provider} />
      {tested && (
        <p role="status" className="text-sm break-words">
          {tested}
        </p>
      )}
    </li>
  );
}

export function ProvidersScreen() {
  const { providers, tests, failure, add, ...actions } = useProviders();

  return (
    <main className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4 pt-8">
      <Link href="/" className="underline">
        All repositories
      </Link>
      <h1 className="text-3xl font-bold tracking-tight">Model providers</h1>
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      {!providers && !failure && <Loading />}
      {providers && <ProviderForm label="New provider" action="Add provider" onSubmit={add} />}
      {providers?.length === 0 && (
        <EmptyState title="No providers yet">Questions are answered without a model.</EmptyState>
      )}
      <ul aria-label="Providers" className="flex flex-col gap-3">
        {providers?.map((provider) => (
          <Row key={provider.id} provider={provider} tested={tests.get(provider.id)} actions={actions} />
        ))}
      </ul>
    </main>
  );
}
