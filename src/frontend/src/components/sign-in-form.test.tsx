import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { SignInForm } from "./sign-in-form";

const push = vi.fn();
vi.mock("next/navigation", () => ({ usePathname: () => "/", useRouter: () => ({ replace: push }) }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  push.mockReset();
});

const answer = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });

async function fill(email: string, password: string) {
  await userEvent.type(screen.getByLabelText("Email"), email);
  await userEvent.type(screen.getByLabelText("Password"), password);
}

describe("SignInForm", () => {
  it("signs in and goes to the repositories", async () => {
    const fetched = vi.fn().mockResolvedValue(answer({ user: {} }));
    vi.stubGlobal("fetch", fetched);
    render(<SignInForm />);
    await fill("a@example.com", "secret123");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(fetched.mock.calls[0][0]).toBe("/api/auth/login");
    expect(push).toHaveBeenCalledWith("/");
  });

  it("creates an account", async () => {
    const fetched = vi.fn().mockResolvedValue(answer({ user: {} }));
    vi.stubGlobal("fetch", fetched);
    render(<SignInForm />);
    await userEvent.click(screen.getByRole("button", { name: "Create an account" }));
    await fill("a@example.com", "secret123");
    await userEvent.click(screen.getByRole("button", { name: "Sign up" }));

    expect(fetched.mock.calls[0][0]).toBe("/api/auth/signup");
  });

  it("shows why it was refused and stays", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(answer({ detail: "Invalid email or password" }, 401)));
    render(<SignInForm />);
    await fill("a@example.com", "wrong-password");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect((await screen.findByRole("alert")).textContent).toContain("Invalid email or password");
    expect(push).not.toHaveBeenCalled();
  });
});
