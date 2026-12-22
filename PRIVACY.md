# Privacy & AI subprocessors

MIRA is a trainer/client fitness platform. This document describes how personal and health-related data is handled.

## What we store

- Account data (email, display name, role)
- Fitness profile (goals, measurements, injuries, diet preferences)
- Workout plans and session progress
- Chat history with Mira (encrypted at rest on the API database)

## AI chat

When a client uses Mira chat after accepting the in-app notice:

1. The API receives the message over HTTPS.
2. Relevant profile fields and recent chat context are sent to the configured LLM provider (OpenAI-compatible API or Google Gemini).
3. The provider returns generated text; the API stores the exchange encrypted at rest.

The API operator chooses the provider via environment variables (`AI_PROVIDER`, API keys). Clients must accept `POST /api/v1/client/llm-consent` before chat is enabled.

Crisis-related messages are **not** sent to the LLM; a fixed safe reply is returned instead.

## Security

See [SECURITY.md](./SECURITY.md) for production requirements and session design.

## Trainer registration

Public trainer self-registration can be disabled in production via `ALLOW_TRAINER_REGISTRATION=false`. Client signup requires a trainer email and invite code.