"use client";

import { useState } from "react";

import { asTheme, type Theme, THEME_COOKIE } from "@/lib/theme";

const YEAR = 60 * 60 * 24 * 365;

export function ThemeSwitch({ initial }: { initial: Theme }) {
  const [theme, setTheme] = useState(initial);

  function choose(chosen: Theme) {
    setTheme(chosen);
    if (chosen) document.documentElement.dataset.theme = chosen;
    else delete document.documentElement.dataset.theme;
    document.cookie = `${THEME_COOKIE}=${chosen}; Path=/; SameSite=Lax; Max-Age=${chosen ? YEAR : 0}`;
  }

  return (
    <label className="mx-auto flex max-w-4xl items-center justify-end gap-2 p-4 text-sm">
      Theme
      <select
        className="rounded-md border border-slate-500 bg-transparent px-2 py-1"
        value={theme}
        onChange={(event) => choose(asTheme(event.target.value))}
      >
        <option value="" className="text-black">
          System
        </option>
        <option value="light" className="text-black">
          Light
        </option>
        <option value="dark" className="text-black">
          Dark
        </option>
      </select>
    </label>
  );
}
