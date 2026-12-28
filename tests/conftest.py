import os
import sys

import pytest

# Ensure imports work for modules in src/
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from src import immoscout, immowelt, kleinanzeigen, vr_immobilien

# The scraper modules keep the driver and the "was blocked" flag in module globals, so a
# test that runs a scraper leaks state into the next one.
_BLOCKED_FLAGS = {
    "immoscout": immoscout,
    "immowelt": immowelt,
    "kleinanzeigen": kleinanzeigen,
    "vr_immobilien": vr_immobilien,
}


@pytest.fixture(autouse=True)
def reset_scraper_globals():
    original = {name: module.was_blocked for name, module in _BLOCKED_FLAGS.items()}
    for module in _BLOCKED_FLAGS.values():
        module.was_blocked = False

    yield

    for name, module in _BLOCKED_FLAGS.items():
        module.was_blocked = original[name]
