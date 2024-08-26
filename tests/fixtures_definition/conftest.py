import pytest


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--fixtures_definition"):
        skip_example = pytest.mark.skip(reason="Need --fixtures_definition to run")
        for item in items:
            if item.get_closest_marker("fixtures_definition"):
                item.add_marker(skip_example)
