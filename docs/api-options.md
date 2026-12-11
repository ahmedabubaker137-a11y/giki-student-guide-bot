# Free API options for GIKI Guide

Checked 11 December 2026. Only Gemini has been tested with this project's credentials; other latency figures below are provider claims, not a benchmark of this app.

| Option | Fit | Free-tier constraints |
|---|---|---|
| Gemini 3.5 Flash-Lite | Current default; source-cited policy answer measured at 1.64 seconds in one localhost test. | Project quotas apply; the free tier is not an uptime guarantee. |
| Groq GPT-OSS 20B | Best next candidate to benchmark. Groq lists approximately 1,000 output tokens/second, which is not the same as end-to-end response latency. | The documented base free limits are 30 requests/minute, 1,000/day, 8,000 tokens/minute and 200,000/day. A 4,000-token retrieval prompt can hit the token cap long before the request cap. |
| OpenRouter free models | Useful for trying open models behind one API; select explicit `:free` models. | Free plan lists 50 requests/day; free capacity and model availability vary. Not the first choice for a shared campus bot. |

Sources: [Gemini model and pricing](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite), [Groq supported models](https://console.groq.com/docs/models), [Groq free limits](https://console.groq.com/docs/rate-limits), [OpenRouter pricing](https://openrouter.ai/pricing), [OpenRouter limits](https://openrouter.ai/docs/api/reference/limits).

Keep Gemini active while testing a second provider with the same reviewed GIKI question set. Compare valid citations, factual accuracy, failures, first-response latency and complete-response latency. A small fast model still needs the correct retrieved evidence. Groq or OpenRouter would require their own server-side API key; the Gemini key cannot authenticate to them.

## Public access

The Sites deployment uses a public audience and serves anonymous visitors without adding application-level ChatGPT sign-in. The Gemini key is a hosted runtime secret, not browser code. Public chat uses best-effort per-isolate throttling and short-lived answer caching. These controls are not durable global quotas; a larger rollout needs an account-level spending/quota cap and stronger centralized rate limiting.
