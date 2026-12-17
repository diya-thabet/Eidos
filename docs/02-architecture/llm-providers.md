---
title: "Language model providers"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Language model providers

Any OpenAI compatible endpoint works: OpenAI, Azure OpenAI, Fanar, Ollama, LM Studio, vLLM, llama.cpp,
LocalAI, Together, Groq. Without one, answers come from the code graph.

## Which configuration wins

1. `?provider_id=` on the request.
2. The provider marked default in the database.
3. `EIDOS_LLM_BASE_URL`, `EIDOS_LLM_API_KEY`, `EIDOS_LLM_MODEL`.
4. None: a stub.

`?model=` overrides the model for one request on the ask, review and docs endpoints.

## Providers in the database

Managed under `/admin/llm-providers` by admins: register, list, update, delete, set default, test, list models,
check readiness. API keys are encrypted and never returned; `?validate_key=true` tests a new key before saving
it. Routes are in the [API reference](api-reference.md).

```bash
curl -X POST http://localhost:8000/admin/llm-providers \
  -H "Content-Type: application/json" \
  -d '{"name":"Ollama","base_url":"http://localhost:11434/v1","default_model":"llama3.1"}'
curl -X POST http://localhost:8000/admin/llm-providers/<id>/set-default
```

From inside a container, reach a model on the host at `http://host.docker.internal:11434/v1`.

Every `/admin/llm-providers` route needs an admin role. Changing a provider's `base_url` removes its stored key.
