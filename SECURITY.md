# Security

## Reporting

If you find a vulnerability, do not open a public issue with exploit details. Contact the repository owner privately.

## Production requirements

The API refuses to start in production unless:

- `SECRET_KEY` is unique and at least 32 characters
- `CHAT_ENCRYPTION_KEY` is set
- `SEED_DEMO_DATA` is false
- `CORS_ORIGINS` does not include localhost

Set `TRUST_PROXY_HEADERS=true` only when the app sits behind a reverse proxy that overwrites `X-Forwarded-For`.

## Session model

- Access token: short-lived JWT, kept in browser memory
- Refresh token: HttpOnly cookie on `/api/v1/auth`
- Password change, logout, and token refresh rotate `token_version` so older JWTs stop working
- Refresh CSRF: `X-Mira-CSRF` must match the `csrf` claim inside the HttpOnly refresh JWT (browser stores CSRF in `sessionStorage` for reloads)
- Production can disable open trainer registration (`ALLOW_TRAINER_REGISTRATION=false`)

See `LLM_CONTEXT.md` and `PRIVACY.md` for the full control list and residual limits.
