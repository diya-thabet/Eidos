---
title: "Front-end analysis"
area: phases
tags: [frontend, design]
source: "every screen photographed on 2026-12-17, this repository analysed, two widths, both themes"
status: live
last_updated: 2026-12-17
---

# Front-end analysis

| Problem | Where it shows | Fixed in phase |
|---|---|---|
| Navigation is eleven underlined links with no mark for the current screen; on a phone it takes three lines | every repository screen | 2 |
| One narrow column (896 px) whatever the screen is, so the graph and tables are cramped | graph, analysis, symbols | 2, 6 |
| Everything is a thin outlined box of the same weight: nothing says what matters most | home, report | 1, 4 |
| No motion: content appears all at once, waiting is the word "Loading…" | every screen | 1, then each |
| The health score is a number and a list of `name: value` lines | report | 4 |
| A table of symbol kinds takes a screen's worth of height | report | 4 |
| The add-repository form is the first and largest thing even when repositories exist | home | 3 |
| Graph controls push the picture below the fold | graph | 6 |
| Answers and documents show Markdown as source | ask, documents | 7, needs approval |

What is sound and stays: the data loading hooks, the text-only rendering of analysed code, the accessible names
the tests rely on, and both themes.

## Before

![Home](before/home-desktop-light.jpg)

![Report](before/report-desktop-light.jpg)

![Graph](before/graph-desktop-light.jpg)

![Report on a phone, dark](before/report-phone-dark.jpg)
