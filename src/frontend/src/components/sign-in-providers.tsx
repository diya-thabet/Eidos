import type { Offered, Problem } from "@/lib/oauth";

import { problem, secondary } from "./ui";

/** Only these words are ever shown, whatever the address bar says. */
const PROBLEMS = new Map<string, string>([
  ["cancelled" satisfies Problem, "Sign-in was cancelled."],
  ["refused", "Sign-in was refused, or took too long. Try again."],
  ["unavailable", "That way of signing in is not set up."],
  ["unreachable", "The Eidos API cannot be reached."],
]);

export function SignInProviders({ providers, error }: { providers: Offered[]; error?: string }) {
  const said = error ? PROBLEMS.get(error) : undefined;
  return (
    <>
      {said && (
        <p role="alert" className={problem}>
          {said}
        </p>
      )}
      {providers.map(({ id, name }) => (
        // a full page load: the browser must leave for the provider, and nothing may fetch this ahead
        <a key={id} href={`/auth/${id}`} className={`${secondary} text-center`}>
          Sign in with {name}
        </a>
      ))}
    </>
  );
}
