# Phase 1 audit: v1-amdg-api (read-only)

Audited: 2026-12-22, branch `staging` @ `418dabc`, working tree clean.
Scope: no application code, config or infra changed. `.env` was not opened. All commands ran in a throwaway
`git archive HEAD` copy under `/tmp/audit/src` with a fresh Python 3.13.11 venv outside the repo, so `load_dotenv()` could not
pick up the real `.env`. The only change to the repo is this file.

Legend: **verified** = I ran it or read the exact line. **inferred** = follows from code, not exercised. **unverified** = could not check.

---

## 0. Headline results

| Check | Result |
|---|---|
| `pip install -r requirements.txt` (Py 3.13.11) | OK, all 116 pins resolve (file is UTF-16, see 6.4) |
| `manage.py check` on **SQLite** | **FAIL**: 2x `fields.E120` (`apps/locations/models/locations.py:69-70`) |
| `manage.py check` on PostgreSQL settings (no live DB) | OK, 0 issues |
| `manage.py check --deploy` (DEBUG=False, 50+ char key) | OK, 0 issues |
| `makemigrations --check --dry-run` (PG settings) | "No changes detected"; no conflict error. DB consistency check skipped (no DB) |
| `manage.py test` on SQLite | **Cannot run**: 1778 tests discovered, aborts creating the test DB (see 3.2) |
| `manage.py spectacular` | exit 0, **0 warnings, 0 errors**, 535 paths / 951 operations |

---

## 1. Versions: in use vs declared

| Component | Declared where | In use / observed | Status |
|---|---|---|---|
| Python (image) | `Dockerfile:2` `python:3.10-slim`; README:24 "3.10+" | 3.10 | **EOL** (3.10 security support ended Oct 2026; from memory of the python.org schedule) |
| Python (CI) | `.github/workflows/deploy.yaml:83` `"3.10"` | 3.10 | **EOL**, matches Dockerfile |
| Python (local) | none | `venv/pyvenv.cfg`: 3.13.11; `python` on PATH: 3.14.0 | drift from CI/prod (3.10). 3.14 is not a Django 5.1 target |
| Django | `requirements.txt` `Django==5.1.5`; README:7 | 5.1.5 | **EOL** (5.1 extended support ended Dec 2025). 5.2 LTS is the supported line. 5.1.5 is also missing every later 5.1.x security patch |
| DRF | `djangorestframework==3.15.2` | 3.15.2 | Behind current minor; OK on Django 5.1. Verify target for 5.2 |
| simplejwt | `==5.4.0` | 5.4.0 | Behind. Not blacklisting, see 5.H3 |
| drf-spectacular | `==0.27.2` | 0.27.2 | Behind; runs clean |
| Channels / Daphne / channels-redis | `4.0.0` / `4.2.1` / `4.2.0` | same | channels 4.0.0 is old (4.2.x is current from memory) |
| Celery / redis-py / django-celery-beat | `5.4.0` / `5.0.1` / `2.7.0` | same | OK |
| Uvicorn | `0.34.0` | same | Runtime server |
| Pillow / cryptography / urllib3 / requests | `11.1.0` / `45.0.5` / `2.3.0` / `2.32.4` | same | Likely behind published fixes; **unverified**, `pip-audit` is outside the allowed commands |
| Stripe SDK | `stripe==13.2.0` | same | n/a |
| Gunicorn / Daphne | `22.0.0` / `4.2.1` | same | **Unused at runtime** (6.3). gunicorn 22 predates the 23.x security fix (from memory) |
| Node | none | no `package.json` in this repo | n/a. Frontend is a separate repo (`v1-amdg-client`) |
| PostgreSQL | `docker-compose.yml:61`, `deploy.yaml:28` `postgres:16-alpine` | 16 | Supported |
| Redis | `docker-compose.yml:50`, `deploy.yaml:41` `redis:7-alpine` | 7 | Floating minor; EOL status **unverified** |
| nginx | `docker-compose.yml:143` `nginx:1.27-alpine` | 1.27 | Superseded mainline branch; **unverified** |
| Mailpit (local only) | `docker-compose.local.yml:83` `:latest` | floating | Unpinned |
| Docker Compose binary on EC2 | `scripts/deploy.sh:20,22` `docker-compose` (v1 syntax) | **unverified** which version is installed | Compose v1 reached EOL in 2023; local compose file uses v2 (`docker compose`) |

Declared == installed: `requirements.txt` is a full `pip freeze` (direct + transitive, `==` pins, no hashes). There is no
`pyproject.toml`, `setup.cfg`, lockfile, or separate dev/test requirements.

---

## 2. Current CI/CD

One workflow: `.github/workflows/deploy.yaml` ("CI/CD"). Triggers (`:6-10`): push and PR to `main` and `staging`.
Top-level `permissions: contents: read` (`:12`). Concurrency: cancel superseded PR runs, never cancel on push (`:16-18`).

### Job `test` (`:21-98`)
- Runner `ubuntu-latest`, 30-min timeout.
- Service containers: `postgres:16-alpine` (user/pass `postgres`/`postgres`, db `amdg_test_db`), `redis:7-alpine`.
- Steps: `actions/checkout@v4` -> `actions/setup-python@v5` (3.10, pip cache) -> `apt install libpq-dev` ->
  `pip install -r requirements.txt` + `pip install tblib` (not in requirements) -> `python manage.py test --parallel --noinput` (`:98`).
- Depends on: nothing.
- Hard-coded values (all throwaway, `:25,50-74`): `SECRET_KEY=test-secret-key-for-ci-only-not-for-production`, `DEBUG="True"`, DB creds,
  `ALLOWED_HOSTS`, `sk_test_ci_fake`, `pk_test_ci_fake`, `whsec_ci_fake`, Redis host/port.
- **`DEBUG: "True"` means no test run ever exercises the production-only settings** (secure cookies, `SameSite=None`, SSL redirect; `core/settings.py:616-624`, `apps/users/api/viewsets.py:1088`).

### Job `deploy` (`:100-166`)
- `needs: test`; runs only on push to `main` (`:102`). **`staging` has no deploy target.** 30-min timeout; own concurrency group `deploy-production`.
- Env: `AWS_REGION=eu-west-2` (`:111`), `APP_DIR=/home/ec2-user/v1-amdg-api` (`:112`), `EC2_INSTANCE_ID` from secret.
- Auth: `aws-actions/configure-aws-credentials@v4` with **long-lived** `secrets.AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` (`:119-120`). No OIDC role.
- Action: `aws ssm send-command` with `AWS-RunShellScript` (`:139-145`): on the instance `git fetch origin main`, `git reset --hard $GITHUB_SHA`,
  `bash scripts/deploy.sh`. Polls up to 150x10s (`:149`), prints stdout/stderr, fails unless `Success`.
- Stored secrets referenced by the workflow: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `EC2_INSTANCE_ID`. No keys committed (`git grep` for AKIA / `sk_live` / `whsec_` / PEM headers found nothing in tracked files; `.env` is untracked and gitignored, `.gitignore:131,178`).

### `scripts/deploy.sh` (run on the EC2 host as root)
1. `scripts/fetch_secrets.sh`: 21 SSM params under `/prod/amdg/v1/` (`fetch_secrets.sh:83,88-96`) written to `/run/app.env`; the instance's `.env` at `/home/ec2-user/v1-amdg-api/.env` is the base layer (`:86,102-104`). Hard-coded: prefix, region `eu-west-2`, paths.
2. `docker-compose build web` **on the production instance** (`deploy.sh:37`). No registry, no ECR push.
3. `up -d db redis`, then `migrate --noinput` and `collectstatic --noinput` in a one-off container **while the old containers are still serving** (`:43-44`).
4. `up -d --remove-orphans` (swap), wait up to 36x5s for `django_app` health (`:47-62`), prune images older than 72h (`:65-66`).
- Rollback is manual (`deploy.sh:10`); migrations are not reverted. No DB backup step. No smoke test beyond the container healthcheck (which is vacuous, see 5.M1).

### Not in CI today
No lint, no type check, no `makemigrations --check`, no `check --deploy`, no OpenAPI generation/diff, no coverage, no dependency or image scan,
no Docker build, no matrix (single Python), no pre-commit. Actions are pinned to major tags, not SHAs.

### Other deployment config
- `docker-compose.yml` (prod): `redis:7`, `postgres:16` (password default `changeme`, `:67`), `web`, `celery_worker`, `celery_beat`, `nginx:1.27`. Uses `env_file: /run/app.env`. DB and Redis data on local Docker volumes on the same host; no backup job in the repo.
- `nginx/nginx.conf`: TLS for `api.amdgevents.co.uk` (hard-coded at `:3,6,7,95`, also `docker-compose.yml:113-114`), cert path under `/etc/letsencrypt`.
- `scripts/certbot-renewal-hook.sh`, `scripts/docker-data-root.sh`: not audited in depth (host-level helpers).

---

## 3. Test status

### 3.1 Inventory (verified)
- 38 test files; ~1816 `def test_` (static grep). Django discovery reports **1778** tests (`Found 1778 test(s)`).
- Layout: per-app `apps/<app>/tests/{api,model,statistics,...}_tests.py` (all 10 apps), plus top-level `tests/api_tests/` (5 files) and `tests/model_tests/` (6 files) for checkout/refund flows.
- Biggest: `apps/events/tests/api_tests.py` (151), `apps/payments/tests/api_tests.py` (107), `apps/products/tests/model_tests.py` (94).

### 3.2 Run result
- **SQLite: cannot run.** `python manage.py test --noinput` (`USE_POSTGRES=False`) -> `sqlite3.OperationalError: near "None": syntax error` while creating the test DB.
  Cause: `CountryLocation.general_sector` / `specific_sector` are `CharField` with no `max_length` (`apps/locations/models/locations.py:69-70`; migration `apps/locations/migrations/0001_initial.py:137,174`).
  Django only allows that on PostgreSQL (`supports_unlimited_charfield`, `django/db/models/fields/__init__.py:1224`). So **the "SQLite local fallback" in README:11,47 is broken** and tests need PostgreSQL.
- **PostgreSQL: not run.** No Postgres/Redis was available in the allowed command set. **Pass/fail counts are therefore unknown.**
- `TODO.md` says: "Ran 1018 tests ... FAILED (failures=3, errors=91)" and "6 fail in global". That is undated, from a different test count (1018 vs 1778), and its two numbers disagree with each other. Treat as stale.
- CI results: not read (would need GitHub API). See open question 2.

### 3.3 What CI runs vs locally
- CI: whole suite, `--parallel`, Postgres 16 + Redis 7, Python 3.10, `DEBUG=True`.
- Local: README:253-259 says `docker-compose exec web python manage.py test` or `python manage.py test`; the latter needs Postgres (and probably Redis for Celery `.delay()`/channels, **inferred**). No coverage tooling is installed (README:259 uses `coverage`, not in `requirements.txt`).

### 3.4 Gaps
1. **~37 tests are never discovered.** Files are named `*_tests.py` (Django default pattern is `test*.py`), so everything relies on star-imports in each `tests/__init__.py`. Not imported:
   - `apps/events/tests/dashboard_presence_consumer_tests.py` (3) and `form_consumer_tests.py` (8) -> **no WebSocket consumer tests run**
   - `apps/payments/tests/completion_tests.py` (6) -> the only test touching `fulfil_outstanding_payments`
   - `tests/api_tests/discount_checkout_tests.py` (20)
   - `tests/global.py` is an aggregator with a Python-keyword filename; it is not collected.
   - No class-name shadowing found between star-imported modules (scripted AST check).
2. No tests for `core/websocket_auth.py` (JWT WebSocket middleware) and no `core/` tests at all.
3. No tests for Celery beat schedule wiring (`core/settings.py:524-546`) or for the 3 bookings cleanup tasks (5.M5).
4. Auth tests exist in `apps/users/tests/api_tests.py` (login/refresh/logout/cookies) but run only with `DEBUG=True`, so prod cookie flags (`Secure`, `SameSite=None`) are untested.
5. No migration tests; `makemigrations --check` is not in CI.
6. Stripe webhook has signature-path tests (`apps/payments/tests/stripe_tests.py:495,508`) that mock `construct_event`.
7. `CELERY_TASK_ALWAYS_EAGER` / `override_settings` appear 0 times in tests: how Celery is handled under test is **unverified**.
8. `tests/api_tests/event_booking_tests.py` has 0 tests; `tests/model_tests/checkout_integrity_tests.py` has 1.

---

## 4. Lint and type status

Configured today: **nothing.** No `pyproject.toml`, `ruff.toml`, `setup.cfg`, `tox.ini`, `mypy.ini`, `pytest.ini`, `.pre-commit-config.yaml`, `.editorconfig`, or `.vscode/`. CI has no lint or type step.
I did not run ruff/flake8/mypy (not in the allowed list, not installed by `requirements.txt`).

Codebase facts that shape a first run (grep, verified):
- 644 `.py` files; ~154.8k non-migration LOC, ~10.6k migration LOC.
- 131 `import *` lines (63 in tests) -> expect F403/F405/F401 noise unless tests packages are exempted or `__all__`-ed.
- 20 `noqa`, 7 `type: ignore`; ~734 of ~5198 `def`s carry a return annotation (~14%) -> mypy/pyright strict is not realistic initially.
- 3 `print(` calls in non-test, non-command code.
- `core/settings.py:247` `USE_L10N` and `:622` `SECURE_BROWSER_XSS_FILTER` are no-ops in Django 5.1 (absent from installed `global_settings.py`).

What a clean run would look like (proposal, to be confirmed):
- `ruff check .` and `ruff format --check .` exit 0 with a minimal ruleset (E, F, W, I; excluding `migrations/`), per-file ignores for `**/tests/__init__.py` (F401/F403).
- `python manage.py check --deploy` clean (already true with DEBUG=False and a long key).
- `makemigrations --check --dry-run` -> "No changes detected" (already true on PG settings).
- Type checking: Pylance/pyright in basic mode on `core/` first; do not gate CI on it yet.

---

## 5. Security and robustness findings

### High

**H1. Cookie-JWT auth has no CSRF protection, and the cookies are `SameSite=None` in production.** (inferred from code; not exploited)
- `core/authentication.py:24-57`: `JWTCookieAuthentication` reads the `access` cookie and authenticates; it never calls CSRF enforcement (`grep enforce_csrf|CSRFCheck` returns nothing in `apps/` or `core/`).
- `apps/users/api/viewsets.py:1088,1172,1464`: in prod, cookies are set `secure=True, samesite='None'`.
- `core/settings.py:366-377`: DRF accepts `FormParser` and `MultiPartParser` besides JSON, so a cross-site HTML form POST (no preflight) will carry the cookie and be authenticated.
- CORS (`settings.py:313-319`) limits who can *read* responses, not who can *send* requests.
- The SPA authenticates with a Bearer header (`v1-amdg-client/src/plugins/api-interceptor.ts:27-31`) and still sends cookies (`credentials: 'include'`, `:7`), so the cookie path stays live.
- Fix direction (Phase 2, not done): enforce CSRF in `JWTCookieAuthentication` for unsafe methods, or drop cookie auth for access tokens, or use `SameSite=Lax/Strict`.

**H2. Config fails open: insecure defaults for `SECRET_KEY` and `DEBUG`.**
- `core/settings.py:108` falls back to a hard-coded `django-insecure-...` key; `:109` defaults `DEBUG` to **True**; `:110` defaults `ALLOWED_HOSTS` to localhost.
- If the env file is missing or a name is misspelled, production starts in debug mode with a publicly known signing key. `SIMPLE_JWT['SIGNING_KEY']` is the same key (`:401`) and WebSocket tokens are verified with it (`core/websocket_auth.py:288-292`), so a known key means forged JWTs.
- Nothing in CI asserts that `DEBUG` is False under the production env.

**H3. Logout and token rotation do not revoke refresh tokens.**
- `rest_framework_simplejwt.token_blacklist` is **not in `INSTALLED_APPS`** (`settings.py:129-143`, verified by grep), so `BLACKLIST_AFTER_ROTATION: True` (`:397`) is silently a no-op.
- The comment at `apps/users/api/viewsets.py:1184-1186` ("blacklists the old one") is therefore wrong.
- `logout` (`viewsets.py:1218-1248`) only deletes cookies; a stolen refresh token stays valid for 7 days (`settings.py:395`).
- Cookie deletion uses `samesite='Lax'` (`:1239,1245`) while cookies are set with `'None'` in prod; browser matching should still work (**unverified** in a browser).

### Medium

**M1. Container healthcheck never reaches the app logic (verified locally with `django.test.Client`).**
- `docker-compose.yml:87` runs `curl -f http://localhost:8000/api/health/`. With `DEBUG=False`, `SECURE_SSL_REDIRECT=True` (`settings.py:617`) and no `SECURE_REDIRECT_EXEMPT`, plain HTTP gets **301**; `curl -f` treats 301 as success.
- Result: `deploy.sh:49-62` can report "healthy" without DB or Redis being checked.
- Whether prod `ALLOWED_HOSTS` includes `localhost` is **unverified** (otherwise it would be a 400 and deploys would fail).
- Related: `apps/users/api/views.py:45,54` return raw exception text (DB host and port) in a public 503 body (observed in my run).
- Related: the "cache" check (`views.py:50-52`) tests the default cache, but `settings.py` defines **no `CACHES`**, so it is LocMemCache, not Redis.

**M2. No throttling anywhere; one "rate limit" is a no-op.**
- `REST_FRAMEWORK` (`settings.py:366-388`) has no `DEFAULT_THROTTLE_CLASSES` / `RATES`. Login, registration (`UserViewSet` create is `AllowAny`, `viewsets.py:323`), forgot-password (`:720`) and verify-email (`:609`) are unthrottled.
- `apps/payments/api/viewsets/discounts.py:382-388` builds a `UserRateThrottle` and sets a scope but **never calls it**; the docstring at `:377` claims "Rate-limited per user to prevent brute-force". Discount-code enumeration is unprotected.

**M3. Sentry sends PII.** `core/settings.py:59` `send_default_pii=True`. The data model includes medical, dietary and emergency-contact records (`apps/attendee/models/personal/`). Only active if `SENTRY_ENABLED=True` and a DSN is set.

**M4. Dockerfile runs as root, installs a compiler in the final image, single stage, floating base tag.** `Dockerfile:2` (EOL Python), `:14-21` (`gcc`, `postgresql-client` in runtime), no `USER`. `COPY . .` at `:28` also copies `tests/`. `.dockerignore` correctly excludes `.env` and `venv/`.

**M5. Three bookings cleanup tasks are not scheduled in code.** `bookings.process_expired_booking_intents`, `bookings.hard_delete_old_booking_intents`, `bookings.cleanup_abandoned_intents` (`apps/bookings/tasks/intent_cleanup.py:20,63,96`) are absent from `CELERY_BEAT_SCHEDULE` (`settings.py:524-546`; only `expire-order-holds`, `mark-completed-events`, `fulfil-outstanding-payments`). They may be registered in the DB via `django_celery_beat` admin; **unverified**. `FULL_DELETE_BOOKING_INTENTS = 10` (`:706`) suggests they are expected to run.

**M6. Deploy pipeline risks.**
- Static AWS keys in GitHub secrets (`deploy.yaml:119-120`); no OIDC.
- Image is built on the live host and migrations run before the swap (`deploy.sh:37-47`): a non-backward-compatible migration breaks the still-running old code; no pre-migrate DB backup; the RunPython migrations in `attendee/0017`, `events/0029`, `products/0012,0018` are irreversible or `noop`-reversed.
- `main` deploys with no staging deploy in between (`deploy.yaml:102`).
- Postgres and Redis run on the same host with local volumes; Redis has no password (`docker-compose.yml:50-56`), only reachable on the compose network.
- `docker-compose` v1 binary (`deploy.sh:20,22`).

**M7. SQLite fallback and local run path are broken** (3.2). New contributors following README:47 cannot run `check`, `migrate` or `test`.

### Low

- **L1.** `core/settings.py:66-69,96-102`: the docstring (`:12-21`) and `USE_SSM`/`ssm_client`/`SSM_PARAM_PREFIX` imply SSM loading in Django, but there is **no SSM code**; `get_secret()` is just `os.getenv`. SSM happens in `scripts/fetch_secrets.sh`. `REQUIRED_SECRETS` (`:71-94`) is unused and the same list is duplicated in `fetch_secrets.sh:88-96` (drift risk).
- **L2.** `.env.example` is missing vars the code reads: `FRONTEND_URL`, `BACKEND_URL` (`settings.py:575,586`; defaults are localhost, so prod emails would link to localhost if unset), `PASSWORD_RESET_TIMEOUT`, `EMAIL_USE_SSL`, `STRIPE_CONNECT_DEFAULT_COUNTRY`, `ORDER_HOLD_*` (x5). It lists `USE_SSM` and `CHANNEL_LAYERS_HOST`, which nothing reads.
- **L3.** `settings.py:350` `CSRF_COOKIE_HTTPONLY=False` (intentional per comment; fine if H1 is fixed via double-submit).
- **L4.** `core/websocket_auth.py:263-265`: WebSocket token travels in the query string (lands in nginx access logs; `nginx.conf` does not suppress it for `/ws/`). Tokens are 5-min, typed, so impact is limited.
- **L5.** `apps/users/api/viewsets.py:1097,1106,1181,1194` hard-code cookie max-ages (15 min / 7 days) instead of reading `SIMPLE_JWT`; they will drift from `JWT_*_LIFETIME` env settings.
- **L6.** `core/authentication.py:48-57`: if an `access` cookie is present but invalid/expired, the request fails with 401 even when a valid `Authorization: Bearer` header is also sent (no fallback).
- **L7.** `docker-compose.local.yml:54,71` publish Postgres/Redis on all interfaces; `:53` password default `changeme`; `:83` `mailpit:latest`.
- **L8.** `nginx/nginx.conf:19` `X-XSS-Protection` is obsolete; `:67-82` static/media proxied to Django (S3 redirect is commented out); `/api/health/` is public.
- **L9.** `requirements.txt` has both `psycopg2` and `psycopg2-binary` (`2.9.10`), plus unused `gunicorn`, `daphne`; test-only `factory_boy`, `Faker` ship in the prod image.
- **L10.** `README.md:370-378` contains stray scratch commands (including a DB container name and `pg_trgm` SQL); `pg_trgm` is referenced by `apps/events/api/filtersets.py:525` but no migration enables it (`git grep TrigramExtension` finds nothing), so it depends on a manual `CREATE EXTENSION` (**unverified** whether prod has it).
- **L11.** Stripe webhook (`apps/payments/api/viewsets/stripe.py:479-520`, `services/stripe/webhooks.py:580-625`) verifies signatures correctly and is `csrf_exempt` as expected. Idempotency of `process_webhook_event` was not reviewed.

---

## 6. README vs code mismatches

| # | README says | Code says |
|---|---|---|
| 1 | Local server: `daphne -b 0.0.0.0 -p 8000 core.asgi:application` (`README:89`) | Dockerfile `CMD` and both compose files use `uvicorn core.asgi:application` (`Dockerfile:37`, `docker-compose.yml:82`, `docker-compose.local.yml:101`). README:18 and :370 also say Uvicorn. Daphne is not in `INSTALLED_APPS` |
| 2 | Python 3.10+ (`README:24`) | CI and Docker use 3.10 (EOL); local venv is 3.13.11; Django 5.1.5 supports 3.10-3.13 |
| 3 | Install from `requirements.txt` | The file is **UTF-16 LE with BOM** (lines render as `\xff\xfe...`). pip handles it (my install succeeded) but `grep`, `cat`, Dependabot, `pip-compile` and many editors do not |
| 4 | `coverage run ... manage.py test` (`README:259`) | `coverage` is not in `requirements.txt` |
| 5 | SQLite local fallback (`README:11,47`) | Broken: E120 on `CountryLocation` (3.2) |
| 6 | `USE_SSM=True` + SSM params read by the app (`README:130,137`) | No SSM code in `settings.py`; done by `scripts/fetch_secrets.sh` (L1) |
| 7 | CI "Builds, Tests, Pushes images to AWS ECR, Deploys via SSM" (`README:157-162`); secrets `AWS_ACCOUNT_ID`, `TEST_DB_PASSWORD` (`:166,170`) | Workflow tests, then deploys via SSM; **builds on the instance, no ECR**; uses only `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `EC2_INSTANCE_ID` |
| 8 | Manual deploy via ECR pull (`README:177-181`) | Not how `scripts/deploy.sh` works (local build) |
| 9 | Logout needs `Authorization: Bearer <token>` (`README:243-247`) | `logout` is `IsAuthenticated` (`viewsets.py:1219`) with default auth = cookie JWT, then Bearer fallback, then Session (`settings.py:367-370`). **Either works.** The real client sends Bearer and cookies (`api-interceptor.ts:7,27-31`). Logout only clears cookies (H3) |
| 10 | `POST /api/auth/register/` (`README:220`), body with `password_confirm` | No such route. Registration is `POST /api/users/` (`apps/users/urls.py:67`, `viewsets.py:323`). Body shape not checked |
| 11 | "Tokens are automatically set as HTTP-only cookies" (`README:241`) | Also returned in the login body (`viewsets.py:1112-1116`) for Bearer use |
| 12 | `docker-compose.override.yml`, `docker-compose.ci.yml` (`README:350-351`) | Neither exists; actual files: `docker-compose.yml`, `docker-compose.local.yml` |
| 13 | Project structure shows only `apps/users` (`README:340-344`) | 10 apps: attendee, bookings, common, events, locations, organisations, payments, products, users, workshops |
| 14 | WebSockets "routes need to be added" (`README:275-277`) | Routing exists: `apps/events/routing.py`, wired in `core/asgi.py:112,119-125` |
| 15 | Prerequisite "PostgreSQL (or use Docker)" | Required for tests (3.2) |
| 16 | Docker services list (`README:112-117`) | Matches prod compose; local compose adds `mailpit` |
| 17 | `.env.example:130` `SSM_PARAM_PREFIX=/prod/amdg/v1/` | Read at `settings.py:67` but unused; `fetch_secrets.sh:83` hard-codes the same string |

---

## 7. OpenAPI (drf-spectacular 0.27.2)

Command: `python manage.py spectacular --file /tmp/audit/openapi.yml` (PostgreSQL settings, no live DB, fake Stripe env).
- **Exit 0; log contains no warnings or errors** (only the Stripe "initialized in TEST mode" line).
- OpenAPI 3.0.3, `info.version` 1.0.0; file ~88.5k lines / 2.5 MB.
- **535 paths, 951 operations**: GET 398, POST 224, PUT 101, PATCH 111, DELETE 117.
- 799 component schemas; 107 tags; **0 duplicate `operationId`s**; 56 operations explicitly marked no-auth.
- Security schemes: `cookieAuth`, `jwtCookieAuth` (`core/authentication.py:60-87`). Note: the scheme is declared as `http bearer`, which is how the SPA authenticates; the cookie flow is described in text only.
- `stripe_webhook_view` is `exclude=True`, so it is not in the schema (`apps/payments/api/viewsets/stripe.py`, decorator just above `:479`).
- Hooks in play: `exclude_duplicate_inventory_paths` (`settings.py:426-440`, removes two router-duplicate paths), `preprocess_timezone_field` (`:443-467`, listed as a *post*processing hook despite the "preprocess" name), 13 `ENUM_NAME_OVERRIDES` (`:478-492`).
- Caveat: generated without a DB; the schema does not depend on DB state here, but model `choices` coming from DB would not be reflected (none seen).
- The client uses a generated SDK (`v1-amdg-client/src/api/sdk.gen.ts`), so an OpenAPI diff gate in CI would catch breaking client changes.

---

## 8. Open questions for you

1. Which Python and Django targets do you want in Phase 2? My default would be Python 3.12 and Django 5.2 LTS (both currently supported). Do you want to go to 3.13?
2. Can you share the recent CI run history for `main`/`staging` (or let me use `gh run list`)? I could not determine the real pass/fail state; `TODO.md` says 3 failures + 91 errors but is undated.
3. Is the ~37-test discovery gap (3.4.1) intentional? (e.g. were the consumer and `discount_checkout_tests` disabled on purpose?) Should I plan to switch to an explicit discovery pattern or pytest-django?
4. Do you want to keep Django's runner or move to pytest? Either way, should SQLite support be restored (add `max_length` to `CountryLocation`, requires a migration) or dropped from the README and local flow?
5. Is `localhost` in the production `ALLOWED_HOSTS`, and is `SECURE_SSL_REDIRECT` working as intended behind nginx? (decides whether M1 is real in prod). Can you confirm what `docker inspect` health reports today?
6. Are the three bookings cleanup tasks (M5) scheduled in the `django_celery_beat` DB tables?
7. Is `pg_trgm` enabled in production? Should an extension migration be added?
8. Should `staging` deploy somewhere (a staging host), or remain test-only? Is there an AWS account / environment for it?
9. Are you willing to move CI auth to GitHub OIDC (an IAM role replaces the static keys)? And to build images in CI and push to ECR, as the README describes, instead of building on the instance?
10. Is Compose v1 (`docker-compose`) really what is installed on the EC2 host?
11. Cookie vs Bearer: which is the intended primary auth for the SPA? That decides the fix for H1 (enforce CSRF on cookie auth, or stop issuing the `access` cookie) and H3 (enable `token_blacklist` and blacklist on logout).
12. Is `send_default_pii=True` (M3) intended, given medical and emergency-contact data?
13. Do you want dependency auditing (`pip-audit`) and image scanning (Trivy) as CI gates? I did not run them in this phase.
14. Lint scope: ruff only, or also a formatter (`ruff format`/black)? Gate on whole repo or only changed files (644 files, 131 star-imports)?
15. Is `daphne`/`gunicorn` removal OK, and should `requirements.txt` be split into runtime/dev and re-encoded as UTF-8?
16. Test-time services: should CI keep real Postgres + Redis service containers, and should the suite run with `DEBUG=False` for the auth/cookie tests?

---

## Appendix: commands run (all in `/tmp/audit/src`, no repo writes)

```
py -3.13 -m venv /tmp/audit/venv313 && pip install -r requirements.txt           # OK
manage.py check                       (USE_POSTGRES=False)  -> 2x fields.E120
manage.py check                       (USE_POSTGRES=True, DB_PORT=5999) -> 0 issues
manage.py check --deploy              (DEBUG=False, long key) -> 0 issues
manage.py makemigrations --check --dry-run (PG settings) -> No changes detected
manage.py test --noinput              (SQLite) -> "Found 1778 test(s)", OperationalError creating test DB
manage.py spectacular --file /tmp/audit/openapi.yml -> exit 0, no warnings
manage.py shell -c <Client().get('/api/health/')> (DEBUG=False) -> 301; with X-Forwarded-Proto -> 503 + DB error text
```
Env used: fake `SECRET_KEY`, fake Stripe values, console email backend. No `.env`, tfvars or secret file was read; no network writes, deploys or AWS calls.
