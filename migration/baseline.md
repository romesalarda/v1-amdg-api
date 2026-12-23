# Test baseline (Python 3.13, Django 5.2.20, django-celery-beat 2.8.0, Postgres 16, Redis 7, `DEBUG=False`)

Run: 2026-12-23 at HEAD `4e1c7f8`, `python manage.py test --noinput --settings=core.test_settings` (sequential). Local run in a
`python:3.13` Linux container against throwaway `postgres:16` and `redis:7` containers, on a `git archive` of HEAD; not a GitHub Actions run.
Same fake env values as the CI job `tests-py313`, `DEBUG=False`. No tests fixed or skipped.

| Result | Count |
|---|---|
| Tests run | 1815 |
| Passed | 1811 |
| Failures | 4 |
| Errors | 0 |
| Skipped | 0 |

Wall time 888 s.

## Failures

All four are in `EventFormConsumerBroadcastTest`; the `_connect_and_auth` helper drains `authenticated` and `presence.list` but not the
`user.joined` message the consumer also sends, so each test reads `user.joined` where it expects its own message.

| Kind | Test id | Reason |
|---|---|---|
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_ping_returns_pong` | AssertionError: 'user.joined' != 'pong' |
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_receives_form_event_broadcast` | AssertionError: 'user.joined' != 'form.created' |
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_receives_form_response_event_broadcast` | AssertionError: 'user.joined' != 'response.created' |
| FAIL | `apps.events.tests.form_consumer_tests.EventFormConsumerBroadcastTest.test_unknown_message_type_does_not_crash` | AssertionError: False is not true |
