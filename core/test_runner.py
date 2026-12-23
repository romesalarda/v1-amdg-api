from django.test.runner import DiscoverRunner

TEST_FILE_PATTERN = "*_tests.py"


class PatternDiscoverRunner(DiscoverRunner):
    """Discover every *_tests.py file, not only test*.py and what package __init__ files import.

    Test packages that star-import their modules are still loaded; Django removes the duplicates.
    """

    @classmethod
    def add_arguments(cls, parser):
        super().add_arguments(parser)
        parser.set_defaults(pattern=TEST_FILE_PATTERN)

    def __init__(self, *args, **kwargs):
        kwargs["pattern"] = kwargs.get("pattern") or TEST_FILE_PATTERN
        super().__init__(*args, **kwargs)
