"use client";

import { type FormEvent, useState } from "react";

import { api, type NewRepo } from "@/lib/api";

import { BranchPicker, useBranches } from "./branch-picker";

import { card, field, primary, problem } from "./ui";

export function AddRepository({ onAdded }: { onAdded: () => void }) {
  const [failure, setFailure] = useState("");
  const { found, look, forget } = useBranches();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form)) as unknown as NewRepo;
    setFailure("");
    try {
      await api("repos", "POST", values);
      form.reset();
      forget();
      onAdded();
    } catch (error) {
      setFailure((error as Error).message);
    }
  }

  return (
    <form onSubmit={submit} className={`${card} grid gap-3 sm:grid-cols-[1fr_2fr_1fr_auto] sm:items-start`}>
      <label className="flex flex-col gap-1">
        Name
        <input className={field} name="name" maxLength={256} placeholder="My project" required />
      </label>
      <label className="flex flex-col gap-1">
        Git URL
        <input
          className={field}
          name="url"
          type="url"
          placeholder="https://github.com/owner/project"
          onBlur={(event) => void look(event.target.value)}
          required
        />
      </label>
      <BranchPicker found={found} />
      <button className={`${primary} sm:mt-7`}>Add repository</button>
      {failure && (
        <p role="alert" className={`${problem} sm:col-span-4`}>
          {failure}
        </p>
      )}
    </form>
  );
}
