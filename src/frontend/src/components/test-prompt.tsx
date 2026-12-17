"use client";

import { type FormEvent, useState } from "react";

import { api } from "@/lib/api";

import { field, problem, secondary } from "./ui";
import { useAction } from "./use-action";
import type { Provider } from "./use-providers";

/** The model's answer, or why there is none; a model that refuses still answers 200. */
type Reply = { response?: string; error?: string };

export function TestPrompt({ provider }: { provider: Provider }) {
  const [message, setMessage] = useState("");
  const reply = useAction<Reply>();
  const { name, id } = provider;

  function send(event: FormEvent) {
    event.preventDefault();
    const body = { message, provider_id: id };
    if (message.trim()) void reply.run(() => api<Reply>("admin/llm-providers/chat", "POST", body));
  }

  return (
    <form onSubmit={send} className="flex flex-col gap-2">
      <div className="flex gap-2">
        <input
          className={`${field} min-w-0 flex-1`}
          aria-label={`Test prompt for ${name}`}
          value={message}
          onChange={(event) => setMessage(event.target.value)}
        />
        <button className={secondary} disabled={reply.busy} aria-label={`Send to ${name}`}>
          Send
        </button>
      </div>
      {reply.failure && (
        <p role="alert" className={problem}>
          {reply.failure}
        </p>
      )}
      {reply.result && (
        <p className="text-sm break-words whitespace-pre-wrap">
          {reply.result.error ? `Failed: ${reply.result.error}` : `Reply: ${reply.result.response}`}
        </p>
      )}
    </form>
  );
}
