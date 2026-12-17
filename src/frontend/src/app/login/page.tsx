import { Icon } from "@/components/icons";
import { SignInForm } from "@/components/sign-in-form";
import { SignInProviders } from "@/components/sign-in-providers";
import { card, enter } from "@/components/ui";
import { offered } from "@/lib/oauth";

type Props = { searchParams: Promise<{ error?: string }> };

const PROMISES = [
  ["report", "A health score you can act on"],
  ["graph", "A map of how the code fits together"],
  ["docs", "Documentation that cites the file and line"],
] as const;

export default async function SignInPage({ searchParams }: Props) {
  const [{ error }, providers] = await Promise.all([searchParams, offered()]);
  return (
    <main className="mx-auto grid w-full max-w-5xl items-center gap-10 p-4 pt-12 lg:grid-cols-2">
      <section className={`${enter} hidden flex-col gap-5 lg:flex`}>
        <p className="text-4xl leading-tight font-bold tracking-tight">Know your codebase before you change it.</p>
        <ul className="flex flex-col gap-3 text-muted">
          {PROMISES.map(([icon, words]) => (
            <li key={icon} className="flex items-center gap-3">
              <span className="rounded-lg bg-accent/15 p-2 text-accent">
                <Icon name={icon} className="size-5" />
              </span>
              {words}
            </li>
          ))}
        </ul>
      </section>
      <div className={`${card} ${enter} mx-auto flex w-full max-w-sm flex-col gap-5 p-7`}>
        <h1 className="text-2xl font-bold">Sign in to Eidos</h1>
        <SignInProviders providers={providers} error={error} />
        <SignInForm />
      </div>
    </main>
  );
}
