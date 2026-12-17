---
title: "Front-end review after the eight phases"
area: phases
tags: [phases, frontend, design]
source: "owner, 2026-12-17: still not modern enough, default controls, a static graph"
status: accepted
last_updated: 2026-12-17
---

# Front-end review after the eight phases

Every screen was photographed in both themes, on a desktop and a phone, with menus open and forms half filled, on a
fresh analysis of this repository.

| What is bad | Decision | Status |
|---|---|---|
| Dropdown choices are black on a dark menu: unreadable | remove the forced black text | done, PR 66 |
| Dropdowns, radio buttons and the branch box look like the browser's defaults | style the native controls; branches fill in by themselves, with no "List branches" button | done, PR 66 |
| Deleting asks with the browser's own box | our own dialog | done, PR 66 |
| The graph cannot be zoomed or moved, shows one level of grouping and no names | a zoomable map by folder, file and symbol, coloured by hotspot | done, PR 65 and the next |
| A wrong address shows the framework's unstyled page | our own "not found" page | done, PR 67 |
| A missing repository shows one red line and no way on | an empty state with a way back | done, PR 67 |
| Long names in analysis tables break letter by letter on a phone | tables scroll sideways and keep names whole | done, PR 67 |
| On a phone the current tab can be out of sight | scroll it into view | done, PR 67 |
| Empty boxes give no hint of what to type | example text in the boxes | done, PR 67 |
