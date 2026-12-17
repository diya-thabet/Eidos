# 0003: How the web app keeps sign-in and analysed content safe

- Status: Proposed
- Date: 2026-12-16

## Context

The web app shows text taken from analysed repositories: symbol names, file paths, generated documents and
diagrams. Whoever writes a repository controls that text. The old page keeps the sign-in token in
`localStorage`, where any injected script can read it.

## Options considered

1. The browser calls the API directly and keeps the token. Simple; one script injection steals the sign-in.
2. The Next.js server passes requests on and keeps the token in a cookie that scripts cannot read.
3. `next.config` rewrites. Fixed when the app is built, so one image cannot serve two installations, and they
   cannot add the token.

## Decision

Option 2.

- The browser talks only to the web app. `/api/*` passes on to `EIDOS_API_URL`, read when the request arrives.
- The token is in an `HttpOnly`, `SameSite=Lax` cookie (`Secure` behind HTTPS) and never reaches page scripts.
- A request that changes something is refused if its `Origin` is not the app's own.
- The request path cannot change which server is called.
- Every response carries a content security policy and the other security headers.
- No `dangerouslySetInnerHTML`, no raw HTML in Markdown, diagrams in strict mode.

## Consequences

The web app needs a running server of its own, not static files.

- The `Origin` check compares with the `Host` the web server receives. A reverse proxy must pass `Host` on,
  or every change is refused; a public address setting is due with the deployment files.

## As built

First slice: password sign-in and sign-in switched off.

GitHub and Google (2026-12-17): the browser visits `/auth/{provider}` and comes back to
`/auth/{provider}/callback`, both outside `/api`. The server checks `state`; the web server passes the API only
that provider's state cookie, puts the token in the session cookie and never shows the API's error text. The
callbacks stay closed under `/api`.
