import re

from widget_clock import __version__


def test_version_format():
    assert re.match(r"^\d+\.\d+\.\d+$", __version__)
