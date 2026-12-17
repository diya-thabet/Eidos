import "./globals.css";

import type { Metadata } from "next";
import { cookies } from "next/headers";
import { connection } from "next/server";
import type { ReactNode } from "react";

import { BrandHeader } from "@/components/brand-header";
import { ThemeSwitch } from "@/components/theme-switch";
import { asTheme, THEME_COOKIE } from "@/lib/theme";

export const metadata: Metadata = {
  title: "Eidos, developed by Althabet",
  description: "Documentation and code health you can trust",
  icons: { icon: "/brand/favicon.svg", apple: "/brand/app-icon.svg" },
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  // every page is rendered per request, so that its scripts carry that request's nonce
  await connection();
  const theme = asTheme((await cookies()).get(THEME_COOKIE)?.value);
  return (
    <html lang="en" data-theme={theme || undefined}>
      <body>
        <BrandHeader />
        {children}
        <footer>
          <ThemeSwitch initial={theme} />
        </footer>
      </body>
    </html>
  );
}
