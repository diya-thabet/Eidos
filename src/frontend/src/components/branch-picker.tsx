import { useState } from "react";

import { api } from "@/lib/api";

import { field } from "./ui";

type Found = { of: string; branches?: string[] };

const usable = (address: string) => URL.canParse(address) && /^(https?|git|ssh):\/\//.test(address);

/** The branch of an address: chosen from the remote's own list when it gives one, else typed. */
export function useBranches() {
  const [found, setFound] = useState<Found>({ of: "" });

  /** Called when the reader has finished with the address, never for half of one. */
  async function look(address: string) {
    if (address === found.of) return;
    if (!usable(address)) return setFound({ of: "" });
    setFound({ of: address });
    const answer = await api<{ branches: string[] }>("repos/branches", "POST", { url: address }).catch(() => ({
      branches: [],
    }));
    // an answer about an address that has since been changed is dropped
    setFound((now) => (now.of === address ? { of: address, branches: answer.branches } : now));
  }

  return { found, look, forget: () => setFound({ of: "" }) };
}

function said({ of, branches }: Found): string {
  if (!of) return "";
  if (!branches) return "Looking for branches…";
  return branches.length ? `${branches.length} branches found` : "No branches found at that address";
}

const usual = (branches: string[]) => ["main", "master"].find((name) => branches.includes(name)) ?? branches[0];

export function BranchPicker({ found }: { found: Found }) {
  const { of, branches } = found;
  return (
    <div className="flex flex-col gap-1">
      <label className="flex flex-col gap-1">
        Branch
        {branches?.length ? (
          <select key={of} className={field} name="default_branch" defaultValue={usual(branches)}>
            {branches.map((branch) => (
              <option key={branch} value={branch}>
                {branch}
              </option>
            ))}
          </select>
        ) : (
          <input className={field} name="default_branch" defaultValue="main" required />
        )}
      </label>
      <p role="status" className="min-h-5 text-sm text-muted">
        {said(found)}
      </p>
    </div>
  );
}
