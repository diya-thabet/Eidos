import "./globals.css";

import type { Metadata } from "next";
import { cookies } from "next/headers";
import { connection } from "next/server";
import type { ReactNode } from "react";

import { ThemeSwitch } from "@/components/theme-switch";
import { asTheme, THEME_COOKIE } from "@/lib/theme";

export const metadata: Metadata = {
  title: "Eidos",
  description: "Documentation and code health you can trust",
  icons: { icon: "/logo-favicon.svg" },
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  // every page is rendered per request, so that its scripts carry that request's nonce
  await connection();
  const theme = asTheme((await cookies()).get(THEME_COOKIE)?.value);
  return (
    <html lang="en" data-theme={theme || undefined}>
      <body>
        {children}
        <footer>
          <ThemeSwitch initial={theme} />
        </footer>
      </body>
    </html>
  );
}
