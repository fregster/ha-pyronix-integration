# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed  # type: ignore[import-untyped]  # the HA test plugin ships no py.typed

from custom_components.pyronix_cloud.arming_followup import (
    MAX_RECHECKS,
    RECHECK_SECONDS,
)
from pyronix_cloud.testing.fake_panel import PanelBehaviour
from tests.integration.conftest import PERSISTENT

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from pyronix_cloud.testing.fake_cloud import FakeCloud

STAYS_SETTING = PanelBehaviour(set_statuses=(3,))
RARE_POLLS = {"scan_interval": 60}  # so only the re-checks open sessions


def commands_sent(cloud: FakeCloud) -> int:
    return sum(len(panel.received_commands) for panel in cloud.panels)


async def tick(hass: HomeAssistant, times: int = 1) -> None:
    """Let ``times`` re-check delays pass, one after another."""
    for step in range(1, times + 1):
        later = dt_util.utcnow() + timedelta(seconds=step * (RECHECK_SECONDS + 1))
        async_fire_time_changed(hass, later)
        await hass.async_block_till_done(wait_background_tasks=True)


@pytest.mark.parametrize("entry_options", [RARE_POLLS])
@pytest.mark.parametrize("panel_behaviour", [STAYS_SETTING])
async def test_rechecks_while_setting_then_gives_up(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    await loaded.runtime_data.async_arm([0])
    before = len(cloud.sessions)
    sent = commands_sent(cloud)
    await tick(hass)
    assert len(cloud.sessions) == before + 1
    await tick(hass, MAX_RECHECKS + 3)
    assert len(cloud.sessions) == before + MAX_RECHECKS
    assert commands_sent(cloud) == sent  # re-checks only read


async def test_no_recheck_when_nothing_is_setting(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    before = len(cloud.sessions)
    await loaded.runtime_data.async_disarm([0])
    after = len(cloud.sessions)
    await tick(hass)
    assert after == before + 1
    assert len(cloud.sessions) == after


@pytest.mark.parametrize("entry_options", [RARE_POLLS])
@pytest.mark.parametrize("panel_behaviour", [STAYS_SETTING])
async def test_disarm_drops_the_pending_recheck(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    await loaded.runtime_data.async_arm([0])
    await loaded.runtime_data.async_disarm([0])
    before = len(cloud.sessions)
    await tick(hass)
    assert len(cloud.sessions) == before


@pytest.mark.parametrize("entry_options", [PERSISTENT])
@pytest.mark.parametrize("panel_behaviour", [STAYS_SETTING])
async def test_live_mode_needs_no_recheck(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    await loaded.runtime_data.async_arm([0])
    before = len(cloud.sessions)
    await tick(hass)
    assert len(cloud.sessions) == before
