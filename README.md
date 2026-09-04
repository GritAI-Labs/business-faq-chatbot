---
title: Business FAQ Chatbot
emoji: ☕
colorFrom: yellow
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
---

# Business FAQ Chatbot 🤖☕

A drop-in **AI customer-support assistant** for any small business. Point it at a single
`business.json` and it answers customer questions — hours, services, policies, orders —
using **only** that business's real info. It streams answers live and **refuses to make
things up**: if the answer isn't in the data, it says so and offers the phone number.

> Project **#1** of my *"30 AI Projects in 15 Days"* build-in-public challenge.

**▶ Live demo: https://chatbot.gritai.solutions**

![demo](demo.png)

## Why it's useful
Small businesses lose customers to unanswered "are you open?" / "do you have X?" messages.
This drops onto any site or number and answers instantly, 24/7 — grounded in the owner's
own facts, no hallucinated prices or policies.

## What it demonstrates
- **Grounded RAG-lite** — the business data is injected into the system prompt with strict
  "answer only from this" instructions, so responses stay factual.
- **Live token streaming** (Server-Sent Events) with a typing indicator — real chat UX.
- **Backend-agnostic** — auto-selects the **Claude API** if `ANTHROPIC_API_KEY` is set,
  otherwise a local **Ollama** model. Same code, hosted or fully local.
- **One-file config** — swap `business.json` to re-skin it for any business in seconds.

## Run it locally
```bash
pip install -r requirements.txt

# Option A — Claude API (recommended)
export ANTHROPIC_API_KEY=sk-ant-...
python app.py                         # http://127.0.0.1:8500

# Option B — local Ollama (no API key, needs Ollama running)
export OLLAMA_URL=http://127.0.0.1:11434
export OLLAMA_MODEL=qwen2.5:7b
python app.py
```

## Deploy (always-on, free)
Ships with a `Dockerfile` — works on **Hugging Face Spaces** (Docker SDK), **Render**,
**Railway**, or **Fly.io**. Set `ANTHROPIC_API_KEY` (or the `OLLAMA_*` vars) as a secret.

## Make it yours
Edit `business.json` — name, hours, services, FAQ, policies, persona. That's the whole config.

---
Built by **Robert Lucyk** · [GritAI Solutions](https://gritai.solutions) ·
part of the [30-in-15 challenge](https://github.com/GritAI-Labs).
