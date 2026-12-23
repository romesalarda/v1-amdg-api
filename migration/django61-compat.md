# Django 6.1 compatibility check (report only, nothing upgraded)

Run: 2026-12-22, Python 3.13.11, throwaway venv and a `git archive` copy of the repo under `/tmp` (no `.env`, fake `SECRET_KEY`/Stripe values,
PostgreSQL settings with no live DB). Django 6.1.4 was the newest 6.1.x on PyPI at the time.
`requirements.txt` was used with `Django==5.1.5` replaced by `Django==6.1.4`. Nothing in the repo was changed except this file.

## Result summary

| Step | Result |
|---|---|
| `pip install -r requirements.txt` (Django 6.1.4) | **FAIL**, resolver conflicts (blockers 1 and 2) |
| `pip install --no-deps` of the same set, then `pip check` | installs; 2 declared-constraint violations (blockers 2, 3) |
| `manage.py check` | **FAIL**, `ImportError` in DRF 3.15.2 (blocker 4) |
| `manage.py check` with only DRF bumped to 3.18.3 | **OK, 0 issues** |
| Test import step (`DiscoverRunner().build_suite([])`) with DRF 3.18.3 | **OK, 1778 tests collected** (same as on 5.1.5) |
| `makemigrations --check --dry-run` with DRF 3.18.3 | No changes detected (DB history check skipped, no DB) |

The test suite was **not executed** against 6.1, only imported. Runtime behaviour changes are not covered here.

## Blockers

| # | Package | Version that fails | Error | Fix available (from PyPI metadata) |
|---|---|---|---|---|
| 1 | asgiref (pin, transitive) | `3.8.1` | `django 6.1.4 depends on asgiref>=3.9.1` vs the `asgiref==3.8.1` pin: `ResolutionImpossible` | bump the pin to `>=3.9.1`; channels, channels-redis and daphne all accept `asgiref<4` |
| 2 | django-celery-beat | `2.7.0` | `django-celery-beat 2.7.0 depends on Django<5.2,>=2.2` | latest 2.9.0 declares `Django<6.1`, so **it also excludes 6.1**. No release declaring 6.1 found |
| 3 | django-timezone-field | `7.2.1` | `has requirement Django<6.1,>=3.2` (`pip check`) | 7.2.2 declares `Django<6.2,>=4.2` and the 6.1 classifier |
| 4 | djangorestframework | `3.15.2` | `ImportError: cannot import name 'cc_delim_re' from 'django.utils.cache'` (`rest_framework/views.py:9`, reached via `core/urls.py:20` -> `drf_spectacular.views`) | 3.18.3 declares `django>=5.2` and the 6.1 classifier; `check` passes with it |

Only blocker 4 is a real import-time failure. Blockers 1 to 3 are declared constraints. I did not verify whether django-celery-beat 2.7.0 and
django-timezone-field 7.2.1 work at runtime on 6.1 (with `--no-deps`, `check` and test collection imported fine). The one exception is
django-celery-beat, where the `<6.1` cap persists in its newest release, so pinning it on 6.1 needs `--no-deps`/override or a newer upstream release.

Packages you named that did not block anything on import: Channels 4.0.0, simplejwt 5.4.0, drf-spectacular 0.27.2, Celery 5.4.0, Stripe 13.2.0.
**django-anymail is not in `requirements.txt`** (the project uses django-ses), so it is not applicable.

## Latest versions declaring Django 6.1 support (PyPI `requires_dist` / classifiers, checked today)

| Package | Pinned now | Latest | Declares 6.1? |
|---|---|---|---|
| djangorestframework | 3.15.2 | 3.18.3 | **Yes** (classifier; `django>=5.2`) |
| django-filter | 25.1 | 26.2 | **Yes** (`Django>=5.2`) |
| django-timezone-field | 7.2.1 | 7.2.2 | **Yes** (`<6.2`) |
| django-phonenumber-field (not pinned here) | n/a | 9.1.0 | Yes |
| django-countries | 7.6.1 | 9.1.0 | **Yes** (classifier; no Django cap in metadata) |
| django-jazzmin | 3.0.1 | 4.4.0 | **Yes** (`django>=5.2`) |
| django-qr-code | 4.2.0 | 5.0.0 | **Yes** (`django>=5.2`) |
| django-ses | 4.2.0 | 4.11.1 | **Yes** (`<7`, py>=3.13) |
| django-celery-beat | 2.7.0 | 2.9.0 | **No**: `Django<6.1` (classifiers up to 6.0) |
| drf-spectacular | 0.27.2 | 0.30.0 | Classifiers up to 6.0 only; metadata `Django>=2.2` (no cap). Worked on 6.1 on import, **6.1 not declared** |
| channels | 4.0.0 | 4.3.2 | Classifiers up to 6.0; `Django>=4.2` (no cap) |
| djangorestframework-simplejwt | 5.4.0 | 5.5.1 | Classifiers up to 5.2; `django>=4.2` (no cap) |
| django-celery-results | 2.5.1 | 2.6.0 | Classifiers up to 5.2; `Django>=3.2.25` (no cap) |
| django-cors-headers | 4.9.0 | 4.9.0 | Classifiers up to 6.0 (no cap) |
| django-storages | 1.14.4 | 1.14.6 | Classifiers up to 5.1; no cap |
| django-money | 3.5.4 | 3.6.2 | Classifiers up to 5.2; no cap |
| django-colorfield | 0.14.0 | 0.14.0 | Classifiers up to 5.2; no Django cap |
| django-imagekit | 6.1.0 | 6.1.1 | No Django metadata |
| django-appconf | 1.2.0 | 1.2.0 | Classifiers up to 6.0; no cap |
| Celery / Stripe / sentry-sdk | 5.4.0 / 13.2.0 / 2.35.2 | 5.7.0 / 17.2.0 / 3.1.0 | Not Django-versioned |

"Declares" means the package metadata or classifiers say so. Absence of a 6.1 classifier is not proof of breakage. Where there is no cap,
only the import-time check above applies. I did not read changelogs or run anything but the commands in the summary table.

## Also noted

- Django 6.1 requires Python 3.12+ (3.13 used here is fine); the current Dockerfile and CI use 3.10, which cannot run it.
- `pip-compile`/resolver: the repo pins every transitive dependency, so any Django bump needs the `asgiref` pin changed together with it.
