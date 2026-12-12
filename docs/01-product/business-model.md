---
title: "Business model (unconfirmed)"
area: product
tags: [product]
source: "docs/archive/ENTERPRISE_EXECUTION_PLAN.md"
status: proposed
last_updated: 2026-12-12
---

# Business model (unconfirmed)

Taken from the old enterprise plan. **Nothing here is confirmed**, and nothing here is built: there is no
billing, and usage is not recorded.

## Revenue model

| Part | Model |
|---|---|
| Base subscription | monthly or yearly, per seat |
| Usage overage | per scan and per model token above the plan |
| Enterprise | custom price, yearly contract |
| Marketplace | GitHub and VS Code listings with a free tier |

## Plan limit types the code supports

`unlimited`, `time_based` (trial days), `token_based` (daily tokens), `scan_based` (monthly scans), `combo`
(all of them). Plans and subscriptions can be managed under `/admin`.

## Targets written in the old plan

| Measure | Second quarter | Fourth quarter |
|---|---|---|
| Monthly revenue | 5 000 USD | 100 000 USD |
| Users | 200 | 5 000 |
| Repositories analysed | 1 000 | 25 000 |

Availability target 99.9 %, and under 200 ms at the 95th percentile for calls without a model. The plan named
these risks: model cost, a failed database migration, one process for everything, data leak, provider outage,
one person holding the knowledge, and scope growth.
