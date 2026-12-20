"""Shared fixtures (Home Assistant tests need pytest-homeassistant-custom-component)."""

from unittest.mock import patch

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def _no_frontend():
    """The test environment has no built frontend: skip it and the card registration."""
    with (
        patch("homeassistant.components.frontend.async_setup", return_value=True),
        patch("custom_components.swedavia_fids.add_extra_js_url"),
    ):
        yield
