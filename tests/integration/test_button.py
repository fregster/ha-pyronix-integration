# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers import entity_registry as er
import pytest

from custom_components.pyronix_cloud.const import DOMAIN
from pyronix_cloud.testing import dump

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from pyronix_cloud.testing.fake_cloud import FakeCloud


@pytest.mark.usefixtures("loaded")
async def test_refresh_reads_the_panel_at_once(
    hass: HomeAssistant, cloud: FakeCloud
) -> None:
    button = er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{dump.PANEL_ID}_refresh"
    )
    assert button is not None
    before = len(cloud.sessions)
    await hass.services.async_call(
        "button", "press", {"entity_id": button}, blocking=True
    )
    assert len(cloud.sessions) == before + 1
