"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { api } from "@/lib/api";

import { field, primary, problem } from "./ui";

export function SignInForm() {
  const router = useRouter();
  const [creating, setCreating] = useState(false);
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setFailure("");
    try {
      await api(creating ? "auth/signup" : "auth/login", "POST", values);
      router.replace("/");
    } catch (error) {
      setFailure((error as Error).message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <label className="flex flex-col gap-1">
        Email
        <input className={field} name="email" type="email" autoComplete="email" required />
      </label>
      <label className="flex flex-col gap-1">
        Password
        <input
          className={field}
          name="password"
          type="password"
          autoComplete={creating ? "new-password" : "current-password"}
          minLength={6}
          required
        />
      </label>
      {failure && (
        <p role="alert" className={problem}>
          {failure}
        </p>
      )}
      <button className={primary} disabled={busy}>
        {creating ? "Sign up" : "Sign in"}
      </button>
      <button type="button" className="underline" onClick={() => setCreating(!creating)}>
        {creating ? "I already have an account" : "Create an account"}
      </button>
    </form>
  );
}
