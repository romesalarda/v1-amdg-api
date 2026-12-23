"""Settings used only when running the test suite: `manage.py test --settings=core.test_settings`.

Everything comes from core.settings (so DEBUG=False keeps the production security settings,
including Secure/SameSite cookies and HSTS). Only the HTTP->HTTPS redirect is turned off,
because the Django test client issues plain-HTTP requests.
"""
from .settings import *  # noqa: F401,F403

SECURE_SSL_REDIRECT = False
TEST_RUNNER = "core.test_runner.PatternDiscoverRunner"
