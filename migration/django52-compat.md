# Django 5.2 LTS compatibility check (report only, nothing upgraded)

Run: 2026-12-22, Python 3.13.11, throwaway venvs and a `git archive` copy of the repo under `/tmp` (no `.env`; fake `SECRET_KEY`/Stripe values;
PostgreSQL settings with no live DB). Latest 5.2 patch on PyPI: **Django 5.2.20**. `requirements.txt` was used with `Django==5.1.5` replaced by `Django==5.2.20`.
The only repo change is this file. The test suite was **not run** against 5.2.

## Summary

**One pin change is enough: `django-celery-beat 2.7.0 -> 2.8.0`.** With that single change (everything else unchanged, including `asgiref==3.8.1`):
`pip install -r` resolves, `pip check` reports no broken requirements, `manage.py check` has 0 issues, `DiscoverRunner().build_suite([])` collects
**1778 tests** (same as on 5.1.5), and `makemigrations --check --dry-run` reports "No changes detected" (DB history check skipped, no DB).

## 1. Resolver and `pip check` results with Django 5.2.20

| Check | Result |
|---|---|
| `pip install -r requirements.txt` | **FAIL**, `ResolutionImpossible`: `django-celery-beat 2.7.0 depends on Django<5.2,>=2.2` |
| `pip install --no-deps` of the same set, then `pip check` | exactly **one** violation: `django-celery-beat 2.7.0 has requirement Django<5.2,>=2.2, but you have django 5.2.20` |
| `manage.py check` on that set (celery-beat 2.7.0 forced in) | OK, 0 issues |

The resolver stops at the first conflict, so `pip check` after a `--no-deps` install is the complete list. There are no other conflicts: DRF 3.15.2,
Channels 4.0.0, simplejwt 5.4.0, drf-spectacular 0.27.2, django-timezone-field 7.2.1, `asgiref==3.8.1` and everything else are accepted by Django 5.2.20 as pinned.

## 2. Newest version declaring Django 5.2 support (PyPI metadata and classifiers)

| Package | Current pin | Newest release | Declares 5.2? | Notes |
|---|---|---|---|---|
| django-celery-beat | 2.7.0 (`Django<5.2`, classifier max 5.1) | 2.9.0 | Yes: 2.8.0 (`<6.0`, 5.2 classifier), 2.8.1 (same), 2.9.0 (`<6.1`, classifier max 6.0) | 2.8.0 is the first release allowing 5.2 |
| djangorestframework | 3.15.2 (`django>=4.2`, classifier max 5.0) | 3.18.3 | Yes from 3.16.0 (classifier 5.2); 3.17.x max 6.0; 3.18.x require `django>=5.2` | 3.15.2 works on 5.2.20 at import time but does not declare it |
| asgiref | 3.8.1 | n/a (transitive) | Django 5.2.20 installed with 3.8.1 and `pip check` is clean | newer channels (4.3.x) need `asgiref>=3.9.0`, see table 4 |
| django-timezone-field | 7.2.1 (`Django<6.1,>=3.2`, classifier max 6.0) | 7.2.2 | Yes (7.2.1 already declares 5.2) | 7.2.2 widens the cap to `<6.2` |
| channels | 4.0.0 (`Django>=3.2`, classifier max 4.1) | 4.3.2 | Yes: 4.3.1 (classifier max 5.2), 4.3.2 (max 6.0) | both need `asgiref<4,>=3.9.0`. 4.0.0 has no Django cap and imported fine |
| djangorestframework-simplejwt | 5.4.0 (`django>=4.2`, classifier max 5.1) | 5.5.1 | Yes from 5.5.1 (5.5.0 max 5.1) | 5.4.0 has no cap and imported fine |
| drf-spectacular | 0.27.2 (`Django>=2.2`, classifier max 5.0) | 0.30.0 | Yes: 0.29.0 (classifier max 5.2), 0.30.0 (max 6.0) | 0.27.2 has no cap and imported fine |

Other pinned packages with a Django classifier below 5.2 (none has a cap that excludes 5.2, and none failed on `check`/import):
django-celery-results 2.5.1 (max 4.2), django-countries 7.6.1 (5.0), django-jazzmin 3.0.1 (5.0), django-ses 4.2.0 (5.0), django-storages 1.14.4 (5.0).
These are "undeclared", not "known broken". I did not run the tests, so runtime behaviour is untested.

## 3. Verification with the minimum change (celery-beat 2.8.0)

| Command | Result |
|---|---|
| `pip install -r requirements.txt` (Django 5.2.20, celery-beat 2.8.0) | OK |
| `pip check` | No broken requirements found |
| `manage.py check` | System check identified no issues (0 silenced) |
| `DiscoverRunner().build_suite([])` | 1778 tests collected |
| `makemigrations --check --dry-run` | No changes detected |

## 4. Exact pin changes

Required (needed for 5.2 to install):

| Package | Current | Required | Reason |
|---|---|---|---|
| Django | 5.1.5 | 5.2.20 | target (latest 5.2 patch) |
| django-celery-beat | 2.7.0 | 2.8.0 (or 2.8.1) | 2.7.0 declares `Django<5.2`; 2.8.0 is the first release with `Django<6.0` and the 5.2 classifier |

Optional, to get every Django-facing package onto a release that declares 5.2 (not needed for install, `check`, test collection or migrations):

| Package | Current | Suggested | Reason |
|---|---|---|---|
| djangorestframework | 3.15.2 | 3.16.1 (smallest jump declaring 5.2) | classifier max 5.0 today |
| djangorestframework-simplejwt | 5.4.0 | 5.5.1 | first release declaring 5.2 |
| drf-spectacular | 0.27.2 | 0.29.0 | first release listing 5.2 among the newest I checked (0.29.0 max 5.2) |
| channels | 4.0.0 | 4.3.1 | declares 5.2; requires `asgiref>=3.9.0`, so also change the line below |
| asgiref | 3.8.1 | `>=3.9.0` (only with channels 4.3.x) | channels 4.3.x dependency |
| django-timezone-field | 7.2.1 | no change | already declares 5.2 |

Not checked: the changelogs and behaviour changes of the optional bumps, and whether 3.16.x, simplejwt 5.5.x, spectacular 0.29 or channels 4.3 change
the generated OpenAPI schema or runtime behaviour. Those need the test suite and a schema diff.

## Also noted

- Django 5.2 5.2.20 declares `requires_python >=3.10` (classifiers 3.10 to 3.14), so the current Dockerfile and CI (3.10) can run it; this check used 3.13 only. The 3.10 interpreter was not tested.
- `django-anymail` is not in `requirements.txt` (the project uses `django-ses`), so it does not apply.
