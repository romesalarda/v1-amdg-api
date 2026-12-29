---
paths:
  - "apps/**/*.py"
---

# Django app standards

Checklist for every change under `apps/`. Layout lives in `CLAUDE.md`; models in `docs/DATA_MODEL.md`.

## Where logic lives
- [ ] Business rules go in models, managers and small service functions. Views orchestrate, forms validate; neither holds core rules.
- [ ] No business logic in signals.
- [ ] `Model.clean()` is the single source of truth for model-level invariants; forms do not re-implement them. Form-only concerns (M2M consistency, timezone interpretation) stay in the form.
- [ ] `save()` does not call `full_clean()`. Code creating objects outside forms must call `full_clean()` or use a service that does.

## Database
- [ ] Declare invariants as `UniqueConstraint`, `CheckConstraint(condition=...)` and indexes where possible.
- [ ] `on_delete` with intent: PROTECT for reference data, CASCADE only for owned children, SET_NULL for optional links.
- [ ] Explicit `related_name`, `TextChoices`, verbose names, `__str__` on every model, `get_absolute_url` where a detail view exists.
- [ ] Reference other apps by string (`"organisations.Organisation"`) and users via `settings.AUTH_USER_MODEL`.
- [ ] Never `null=True` on text fields; choose blank vs null deliberately.
- [ ] `transaction.atomic` for multi-write operations; `update_fields` on partial saves.
- [ ] Never edit an applied migration. Keep migrations small, generated, reviewed, with no data changes and no raw SQL unless justified in a comment.

## Time
- [ ] Datetimes are timezone-aware. Use `django.utils.timezone.now()` and `zoneinfo`; never `datetime.now()` or naive values.
- [ ] Store UTC; keep an IANA timezone name beside it for display.

## Queries
- [ ] Managers must not import models at module level (use `Q`, strings, lazy lookups). Keep `objects` as the custom manager.
- [ ] Avoid N+1 with `select_related` / `prefetch_related` in managers; assert query counts in view tests.

## Forms and views
- [ ] Field checks in `clean_<field>()`, cross-field checks in `clean()`; call `super().clean()`; every `ValidationError` has a `code`.
- [ ] Views are thin, class-based, use permission mixins from `calendars.permissions`, and return 404 (not 403) for anything the viewer must not know exists.

## Style and tests
- [ ] Type hints on public functions and methods, short docstrings, absolute imports, ruff clean.
- [ ] pytest + pytest-django on Postgres; factory-boy factories in `tests/factories.py`; Arrange-Act-Assert, one behaviour per test, parametrise edge cases, no sleeps, no order dependence, pass time as arguments instead of patching.
- [ ] Unit tests live in `apps/<app>/tests/`; aim for at least 90 percent coverage on new apps.
