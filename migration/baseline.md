# Test baseline (Python 3.13, Django 5.2.20, Postgres 16, Redis 7, `DEBUG=False`)

Run: 2026-12-23, `python manage.py test --noinput --settings=core.test_settings` (sequential). Local run in a `python:3.13` Linux
container against throwaway `postgres:16` and `redis:7` containers, on a copy of the tracked files; not a GitHub Actions run.
Same fake env values as the CI job (`SECRET_KEY`, `STRIPE_*_fake`, ...) with `DEBUG=False`. No tests fixed or skipped.

## Harness changes

- `core/test_settings.py`: imports `core.settings` unchanged and sets only `SECURE_SSL_REDIRECT = False`
  (the test client uses plain HTTP). HSTS, `SECURE_PROXY_SSL_HEADER`, Secure/SameSite cookie flags, `X_FRAME_OPTIONS` etc. are the production values.
- `core/test_runner.py` (`PatternDiscoverRunner`): default pattern `*_tests.py` (Django's command default is `test*.py`). Test packages that
  star-import their modules are still loaded and Django removes duplicates. Discovery went from 1778 to **1815** tests; the 37 new tests are in
  `apps/events/tests/dashboard_presence_consumer_tests.py`, `apps/events/tests/form_consumer_tests.py`, `apps/payments/tests/completion_tests.py`
  and `tests/api_tests/discount_checkout_tests.py`, which no `__init__.py` imported.
- CI job `tests-py313` now passes `--settings=core.test_settings`.
- Verified inside the run: `settings.DEBUG` is `False` (before and after `setup_test_environment`), `SECURE_SSL_REDIRECT` is `False`,
  `SECURE_HSTS_SECONDS` 31536000 (subdomains, preload), `SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE` `True`, SameSite `Lax`.

| Result | Count |
|---|---|
| Tests run | 1815 |
| Passed | 1808 |
| Failures | 4 |
| Errors | 3 |
| Skipped | 0 |

Wall time 882 s. The old baseline (1778 tests, 858 failures, 10 errors) was almost entirely `SECURE_SSL_REDIRECT` 301s; all of those now pass.

## Failures

| Kind | Test id | File | Reason |
|---|---|---|---|
| ERROR | `tests.api_tests.discount_checkout_tests.CheckoutWithDiscountCodeMetadataTests.test_checkout_metadata_contains_applied_discounts_snapshot` | `tests/api_tests/discount_checkout_tests.py` | AttributeError: module 'apps.bookings.services.checkout_finaliser' has no attribute 'BookingCheckoutFinaliser' |
| ERROR | `tests.api_tests.discount_checkout_tests.CheckoutWithDiscountCodeMetadataTests.test_checkout_metadata_contains_discount_code` | `tests/api_tests/discount_checkout_tests.py` | AttributeError: module 'apps.bookings.services.checkout_finaliser' has no attribute 'BookingCheckoutFinaliser' |
| ERROR | `tests.api_tests.discount_checkout_tests.CheckoutWithDiscountCodeMetadataTests.test_checkout_without_code_metadata_has_no_discount` | `tests/api_tests/discount_checkout_tests.py` | AttributeError: module 'apps.bookings.services.checkout_finaliser' has no attribute 'BookingCheckoutFinaliser' |
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_ping_returns_pong` | `apps/events/tests/form_consumer_tests.py` | AssertionError: 'user.joined' != 'pong' |
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_receives_form_event_broadcast` | `apps/events/tests/form_consumer_tests.py` | AssertionError: 'user.joined' != 'form.created' |
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_receives_form_response_event_broadcast` | `apps/events/tests/form_consumer_tests.py` | AssertionError: 'user.joined' != 'response.created' |
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_unknown_message_type_does_not_crash` | `apps/events/tests/form_consumer_tests.py` | AssertionError: False is not true |
