---
name: new-django-app
description: Scaffold a new Django app in this repo's layout (apps/<app>, one file per model, manager, form and view group). Use when asked to add an app.
---

# New Django app

Conventions: `CLAUDE.md` (layout) and `.claude/rules/django-apps.md` (standards). Do not restate them here.

1. `mkdir apps/<app>` with `models/ managers/ forms/ views/ migrations/ tests/`, each with `__init__.py`. Add `admin.py`, `urls.py` (set `app_name`) and `permissions.py` only where needed.
2. `apps.py`: `name = "apps.<app>"`, `default_auto_field = "django.db.models.BigAutoField"`, readable `verbose_name`.
3. One model per file inheriting `core.models.TimeStampedModel`; re-export each in `models/__init__.py` with `__all__` so Django registers them. Same re-export pattern for managers, forms and views.
4. Add `"apps.<app>"` to `LOCAL_APPS` in `config/settings/base.py` and include the URLs in `config/urls.py`.
5. Tests in `apps/<app>/tests/`: `factories.py` plus `test_models_*`, `test_managers_*`, `test_forms_*`, `test_views_*`, `test_admin.py`.
6. Register every model in `admin.py` (list_display, list_filter, search_fields, ordering, autocomplete/raw_id fields, membership inlines).
7. Run: `python manage.py makemigrations <app>`, `makemigrations --check --dry-run`, `coverage run -m pytest apps/<app>` and `coverage report --include="apps/<app>/*"`, `ruff check .`, `ruff format --check .`, `python manage.py check`.
