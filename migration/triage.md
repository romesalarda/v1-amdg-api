# Baseline triage (Python 3.13, `DEBUG=False`, `core.test_settings`)

No application code or tests were changed. `migration/baseline.md` is untouched.

## 1. Discount checkout (3 ERRORs) - stale test, already edited at HEAD

- `BookingCheckoutFinaliser` **existed and was removed**. Commit `494af24` (2026-10-12, "refactored checkout finaliser to remove classes")
  turned the class into module-level functions (`finalize_from_payment`, `finalize_for_stripe`, `finalize_for_bank_transfer`)
  and updated the viewset, `services/__init__.py`, `payments/signals.py` and `checkout_integrity_tests.py`, but not `discount_checkout_tests.py`.
  `checkout_finaliser` (the module) still exists. The only remaining mention of the class is a comment at `apps/bookings/api/viewsets/booking.py:765`.
- The test's patch target was `...checkout_finaliser.BookingCheckoutFinaliser.finalize_for_bank_transfer` (set in `abd3d4b`, 2026-06-26).
- Commit `4e1c7f8` (HEAD) already changed it to `...checkout_finaliser.finalize_for_bank_transfer`. So `baseline.md` records the
  pre-edit text; **at HEAD these 3 tests no longer error** (see section 3).
- Test expectation: `Payment.metadata['discount_code']` equals the submitted code, and `metadata['applied_discounts_snapshot']` is a list
  with `attendee_index`, `package_id`, `discount_breakdown`, `total_discount`. Current code does produce both
  (`booking.py:628-640`, `CheckoutPricingCalculator`), and the tests pass.
- Note: the viewset imports `finalize_for_bank_transfer` by name, so patching the module attribute may not affect the viewset's reference.
  The tests pass anyway (the real finaliser runs); the mock is likely ineffective. Not changed.
- Classification: **stale test** (not a regression); already addressed in `4e1c7f8`.

## 2. Form consumer (4 FAILs) - stale test, pre-existing

- `BaseEventConsumer` (`apps/events/consumers/base.py`) on authentication sends `authenticated`, then `broadcast_presence('joined')`
  (line ~384), which does a `group_send` of `user.joined` to the presence group (including the sender's own channel), then sends `presence.list`.
  Messages the client sees: `authenticated`, `presence.list`, `user.joined`.
- The test helper `_connect_and_auth` (`form_consumer_tests.py`) drains only two (`authenticated`, `presence.list`) and does not wait for or
  discard `user.joined`. The next `receive_json_from` therefore gets `user.joined` (3 tests), and `receive_nothing` sees it (1 test).
- Base consumer and test are unchanged since their introduction (`6a4f3aa` 2026-01-27, `7bb456b` 2026-06-08); the test was never
  discovered by the default runner until the `*_tests.py` pattern was added in the harness.
- Classification: **stale test / pre-existing**, not a regression and not Django-related.

## 3. Django 5.1.5 run

Harness identical to baseline (`core.test_settings`, DEBUG=False, postgres:16, redis:7, python:3.13, sequential, CI fake env), HEAD tree,
`requirements.txt` from `4e1c7f8^` (Django==5.1.5, django-celery-beat==2.7.0). Verified `Django 5.1.5` in the container.

| Result | Django 5.2.20 (baseline.md) | Django 5.1.5 |
|---|---|---|
| Discovered / run | 1815 | 1815 |
| Passed | 1808 | 1811 |
| Failures | 4 | 4 |
| Errors | 3 | 0 |
| Skipped | 0 | 0 |
| Wall time | 882 s | 803 s |

Failure-list diff vs `baseline.md`:
- Same 4 `form_consumer_tests` FAILs on both.
- The 3 `discount_checkout_tests` ERRORs are absent on 5.1.5. This is **not a Django-version effect**: the run used the HEAD test text, which
  `4e1c7f8` had already edited. The 5.2.20 figure in `baseline.md` predates that edit (or was run on the old text). I did not re-run 5.2.20;
  doing so would confirm that HEAD is 4 failures on both versions.
- No new failures on 5.1.5.

Raw log: not committed (kept at `/tmp/triage_out/test.log` in the local temp dir).
