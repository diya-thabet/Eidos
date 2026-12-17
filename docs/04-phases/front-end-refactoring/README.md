---
title: "Front-end refactoring"
area: phases
tags: [phases, frontend, design]
source: "owner, 2026-12-17: the web app has no modern look and no animation"
status: accepted
last_updated: 2026-12-17
---

# Front-end refactoring

**Goal:** a web app that looks and feels like a product someone would pay for, without losing anything it does.
What is wrong today: [analysis](analysis.md).

## Rules for every phase

- Tailwind CSS only. `globals.css` holds tokens and base styles; no other style sheet.
- No new package, web font or CDN without the owner's yes. Icons are small SVG components of our own.
- Althabet's colours stay. Red, amber and green mean status and risk, nothing else.
- Every animation is behind `motion-safe:`: a reader who asks for less motion gets none.
- Data from the analysed code is shown as text. The content security policy stays as strict.
- Every row of [web parity](../../02-architecture/web-parity.md) keeps working.

## Phases

| Phase | What it delivers | Done when | Status |
|---|---|---|---|
| 1. Foundation | surfaces, depth and type tokens; `ui/` components (button, card, field, badge, stat, skeleton, empty state); icons | every screen takes its looks from the shared parts | done |
| 2. Shell | top bar, repository sidebar with the current screen marked, tabs on phones, page heading | every screen is reached in one click and works at 390 px | done |
| 3. Home and sign-in | repository cards in a grid, add-repository panel, live progress, empty state | a first visitor knows what to do without reading docs | done |
| 4. Report and analysis | score ring, category bars, stat tiles, readable tables | the state of a repository is clear at a glance | done |
| 5. Explore | files, symbols, symbol page and source in one consistent layout | moving from a list to the code keeps the reader's place | done |
| 6. Graph, risk and trends | full-width graph with a toolbar and side panel, animated radar and trend lines | the graph is usable without scrolling past its controls | done |
| 7. Ask, review and documents | answer and review layouts with evidence cards; providers and snapshots | waiting states are visible; nothing jumps when it arrives | done |
| 8. Polish | responsive and accessibility sweep, reduced motion, before-and-after pictures | no axe violations in either theme on any screen | done |

Each phase is one pull request and passes unit tests, browser tests, accessibility checks in light and dark, the
build, and code health 9 or better on the files it touches.

This carries on from phase 6 of the [redesign plan](../redesign-plan.md), which rebuilt the screens but not their
look.

## Before and after

All eight phases were built on 2026-12-17.

| Screen | Before | After |
|---|---|---|
| Repositories | [before](before/home-desktop-light.jpg) | [after](after/home-desktop-light.jpg) |
| Report | [before](before/report-desktop-light.jpg) | [after](after/report-desktop-light.jpg) |
| Graph | [before](before/graph-desktop-light.jpg) | [after](after/graph-desktop-light.jpg) |
| Report on a phone, dark | [before](before/report-phone-dark.jpg) | [after](after/report-phone-dark.jpg) |

## Asked of the owner

- **Rendering Markdown** in answers and documents needs one package. Until it is approved they stay as text.

## Queued after these phases

Search by meaning: see the [backlog](../../07-management/backlog.md).

## Second pass

The owner found it still not modern enough: [what was wrong and what was decided](review-2.md).
