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

| What is bad | Decision |
|---|---|
| Dropdown choices are black on a dark menu: unreadable | remove the forced black text |
| Dropdowns, radio buttons and the branch box look like the browser's defaults | style the native controls; branches fill in by themselves, with no "List branches" button |
| Deleting asks with the browser's own box | our own dialog |
| The graph cannot be zoomed or moved, shows one level of grouping and no names | a zoomable map by folder, file and symbol, coloured by hotspot |
| A wrong address shows the framework's unstyled page | our own "not found" page |
| A missing repository shows one red line and no way on | an empty state with a way back |
| Long names in analysis tables break letter by letter on a phone | tables scroll sideways and keep names whole |
| On a phone the current tab can be out of sight | scroll it into view |
| Empty boxes give no hint of what to type | example text in the boxes |
