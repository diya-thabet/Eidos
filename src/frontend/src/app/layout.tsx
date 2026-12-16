import "./globals.css";

import type { Metadata } from "next";
import { connection } from "next/server";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Eidos",
  description: "Documentation and code health you can trust",
  icons: { icon: "/logo-favicon.svg" },
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  // every page is rendered per request, so that its scripts carry that request's nonce
  await connection();
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
