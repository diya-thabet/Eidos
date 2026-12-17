import { SignInForm } from "@/components/sign-in-form";
import { SignInProviders } from "@/components/sign-in-providers";
import { offered } from "@/lib/oauth";

type Props = { searchParams: Promise<{ error?: string }> };

export default async function SignInPage({ searchParams }: Props) {
  const [{ error }, providers] = await Promise.all([searchParams, offered()]);
  return (
    <main className="mx-auto flex max-w-sm flex-col gap-6 p-4 pt-16">
      <h1 className="text-2xl font-bold">Sign in to Eidos</h1>
      <SignInProviders providers={providers} error={error} />
      <SignInForm />
    </main>
  );
}
