"use client";

import { type FormEvent, useState } from "react";

import { api, type NewRepo } from "@/lib/api";

import { card, field, primary, problem, secondary } from "./ui";

/** The branch box, which can be filled from the remote's own list. */
function BranchPicker() {
  const [branches, setBranches] = useState<string[]>();

  async function list(button: HTMLButtonElement) {
    const address = button.form?.elements.namedItem("url") as HTMLInputElement;
    if (!address.value || !address.reportValidity()) return;
    const found = await api<{ branches: string[] }>("repos/branches", "POST", { url: address.value }).catch(
      () => ({ branches: [] }),
    );
    setBranches(found.branches);
  }

  return (
    <div className="flex flex-col gap-1">
      <label className="flex flex-col gap-1">
        Branch
        <input className={field} name="default_branch" defaultValue="main" list="branches" required />
      </label>
      <datalist id="branches">
        {branches?.map((branch) => (
          <option key={branch} value={branch} />
        ))}
      </datalist>
      <button type="button" className={secondary} onClick={(event) => void list(event.currentTarget)}>
        List branches
      </button>
      <p role="status" className="text-sm opacity-80">
        {branches && (branches.length ? `${branches.length} branches found` : "No branches found at that address")}
      </p>
    </div>
  );
}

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
      <BranchPicker />
      <button className={primary}>Add repository</button>
      {failure && (
        <p role="alert" className={`${problem} sm:col-span-4`}>
          {failure}
        </p>
      )}
    </form>
  );
}
