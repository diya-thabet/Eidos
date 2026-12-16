"use client";

import { type FormEvent, useState } from "react";

import { api, type NewRepo } from "@/lib/api";

import { card, field, primary, problem } from "./ui";

export function AddRepository({ onAdded }: { onAdded: () => void }) {
  const [failure, setFailure] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form)) as unknown as NewRepo;
    setFailure("");
    try {
      await api("repos", "POST", values);
      form.reset();
      onAdded();
    } catch (error) {
      setFailure((error as Error).message);
    }
  }

  return (
    <form onSubmit={submit} className={`${card} grid gap-3 sm:grid-cols-[1fr_2fr_1fr_auto] sm:items-end`}>
      <label className="flex flex-col gap-1">
        Name
        <input className={field} name="name" maxLength={256} required />
      </label>
      <label className="flex flex-col gap-1">
        Git URL
        <input className={field} name="url" type="url" required />
      </label>
      <label className="flex flex-col gap-1">
        Branch
        <input className={field} name="default_branch" defaultValue="main" required />
      </label>
      <button className={primary}>Add repository</button>
      {failure && (
        <p role="alert" className={`${problem} sm:col-span-4`}>
          {failure}
        </p>
      )}
    </form>
  );
}
