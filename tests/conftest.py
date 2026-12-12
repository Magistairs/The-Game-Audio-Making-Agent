from pathlib import Path

import pytest

FUNCTIONAL = Path(__file__).parent / "functional"


def pytest_collection_modifyitems(items):
    for item in items:
        if FUNCTIONAL in item.path.parents:
            item.add_marker(pytest.mark.functional)
