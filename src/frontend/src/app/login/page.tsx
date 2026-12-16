import { SignInForm } from "@/components/sign-in-form";

export default function SignInPage() {
  return (
    <main className="mx-auto flex max-w-sm flex-col gap-6 p-4 pt-16">
      <h1 className="text-2xl font-bold">Sign in to Eidos</h1>
      <SignInForm />
    </main>
  );
}
