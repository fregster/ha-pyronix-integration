# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import SOURCE_REAUTH
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed  # type: ignore[import-untyped]  # the HA test plugin ships no py.typed

from custom_components.pyronix_cloud.const import (
    CONF_MODE,
    CONF_PAUSE_MINUTES,
    DOMAIN,
    MODE_ON_DEMAND,
    MODE_PERSISTENT,
    SERVICE_PAUSE_LIVE_UPDATES,
    ConnectionState,
)
from pyronix_cloud.testing import dump
from pyronix_cloud.testing.fake_cloud import CloudBehaviour
from tests.integration.conftest import (
    BACKOFF_SECONDS,
    PERSISTENT,
    link_state,
    said_goodbye,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from pyronix_cloud.testing.fake_cloud import FakeCloud


@pytest.fixture
def entry_options() -> dict[str, Any]:
    """Most tests start with live updates on."""
    return PERSISTENT


def entity_id(hass: HomeAssistant, platform: str, key: str) -> str:
    found = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{dump.PANEL_ID}_{key}"
    )
    assert found is not None
    return found


def state_of(hass: HomeAssistant, platform: str, key: str) -> str:
    state = hass.states.get(entity_id(hass, platform, key))
    assert state is not None
    return state.state


async def switch(hass: HomeAssistant, service: str) -> None:
    await hass.services.async_call(
        "switch",
        service,
        {ATTR_ENTITY_ID: entity_id(hass, "switch", "live_updates")},
        blocking=True,
    )
    await hass.async_block_till_done()


async def pause(hass: HomeAssistant, duration: dict[str, int]) -> None:
    await hass.services.async_call(
        DOMAIN,
        SERVICE_PAUSE_LIVE_UPDATES,
        {
            ATTR_ENTITY_ID: entity_id(hass, "switch", "live_updates"),
            "duration": duration,
        },
        blocking=True,
    )
    await hass.async_block_till_done()


async def wait(hass: HomeAssistant, seconds: float) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_entities_in_live_mode(
    hass: HomeAssistant, loaded: MockConfigEntry
) -> None:
    assert loaded.runtime_data.live_control.live
    assert state_of(hass, "switch", "live_updates") == STATE_ON
    assert state_of(hass, "button", "pause_live_updates") == STATE_UNKNOWN
    assert state_of(hass, "sensor", "live_updates_resume") == STATE_UNKNOWN


async def test_turn_off_polls_and_is_saved(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    coordinator = loaded.runtime_data
    await switch(hass, SERVICE_TURN_OFF)
    assert said_goodbye(cloud.sessions[0])
    assert not coordinator.persistent
    assert coordinator.update_interval == timedelta(minutes=2)
    assert len(cloud.sessions) == 2  # the first poll
    assert said_goodbye(cloud.sessions[1])
    assert loaded.options[CONF_MODE] == MODE_ON_DEMAND
    assert state_of(hass, "switch", "live_updates") == STATE_OFF
    assert state_of(hass, "button", "pause_live_updates") == STATE_UNAVAILABLE
    await switch(hass, SERVICE_TURN_OFF)  # already off: nothing happens
    assert len(cloud.sessions) == 2


@pytest.mark.parametrize("entry_options", [{}])
async def test_turn_on_connects_and_is_saved(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    coordinator = loaded.runtime_data
    assert state_of(hass, "switch", "live_updates") == STATE_OFF
    await switch(hass, SERVICE_TURN_ON)
    assert coordinator.persistent
    assert coordinator.update_interval is None
    assert cloud.sessions[-1].relaying
    assert link_state(coordinator) is ConnectionState.CONNECTED
    assert loaded.options[CONF_MODE] == MODE_PERSISTENT
    assert state_of(hass, "switch", "live_updates") == STATE_ON


@pytest.mark.parametrize("entry_options", [{}])
async def test_pause_needs_live_updates_on(
    hass: HomeAssistant, loaded: MockConfigEntry
) -> None:
    with pytest.raises(ServiceValidationError) as raised:
        await pause(hass, duration={"minutes": 5})
    assert raised.value.translation_key == "live_updates_off"
    assert loaded.runtime_data.live_control.paused_until is None


@pytest.mark.usefixtures("loaded")
@pytest.mark.parametrize("duration", [{"hours": 25}, {"seconds": 0}])
async def test_pause_rejects_a_bad_duration(
    hass: HomeAssistant, duration: dict[str, int]
) -> None:
    with pytest.raises(ServiceValidationError) as raised:
        await pause(hass, duration=duration)
    assert raised.value.translation_key == "invalid_pause"


async def test_pause_polls_then_resumes(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    coordinator = loaded.runtime_data
    control = coordinator.live_control
    await pause(hass, duration={"minutes": 3})
    assert said_goodbye(cloud.sessions[0])
    assert not coordinator.persistent
    assert control.enabled
    assert not control.live
    assert control.paused_until is not None
    assert loaded.options[CONF_MODE] == MODE_PERSISTENT  # a restart goes live
    assert state_of(hass, "switch", "live_updates") == STATE_OFF
    resume = state_of(hass, "sensor", "live_updates_resume")
    assert dt_util.parse_datetime(resume) == control.paused_until.replace(microsecond=0)
    await wait(hass, 150)  # a poll while paused
    assert len(cloud.sessions) == 3
    assert not coordinator.persistent
    await wait(hass, 200)  # the pause is over
    assert coordinator.persistent
    assert cloud.sessions[-1].relaying
    assert control.paused_until is None
    assert state_of(hass, "switch", "live_updates") == STATE_ON
    assert state_of(hass, "sensor", "live_updates_resume") == STATE_UNKNOWN


async def test_pause_again_sets_a_new_end(
    hass: HomeAssistant, loaded: MockConfigEntry
) -> None:
    control = loaded.runtime_data.live_control
    await pause(hass, duration={"minutes": 1})
    await pause(hass, duration={"minutes": 10})
    await wait(hass, 120)  # the first end time has passed
    assert control.paused_until is not None
    await wait(hass, 600)
    assert control.live


async def test_turn_on_ends_a_pause(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    control = loaded.runtime_data.live_control
    await pause(hass, duration={"minutes": 30})
    await switch(hass, SERVICE_TURN_ON)
    assert control.live
    assert cloud.sessions[-1].relaying
    sessions = len(cloud.sessions)
    await wait(hass, 1800)  # the old timer is gone
    assert len(cloud.sessions) == sessions


async def test_turn_off_ends_a_pause_for_good(
    hass: HomeAssistant, loaded: MockConfigEntry
) -> None:
    control = loaded.runtime_data.live_control
    await pause(hass, duration={"minutes": 30})
    await switch(hass, SERVICE_TURN_OFF)
    await wait(hass, 1800)
    assert not control.enabled
    assert control.paused_until is None
    assert not loaded.runtime_data.persistent


@pytest.mark.parametrize("entry_options", [{**PERSISTENT, CONF_PAUSE_MINUTES: 7}])
async def test_button_pauses_for_the_options_length(
    hass: HomeAssistant, loaded: MockConfigEntry
) -> None:
    control = loaded.runtime_data.live_control
    before = dt_util.utcnow()
    await hass.services.async_call(
        "button",
        "press",
        {ATTR_ENTITY_ID: entity_id(hass, "button", "pause_live_updates")},
        blocking=True,
    )
    assert control.paused_until is not None
    assert control.paused_until - before >= timedelta(minutes=7)
    assert control.paused_until - before < timedelta(minutes=8)


async def test_failed_resume_retries(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    coordinator = loaded.runtime_data
    await pause(hass, duration={"seconds": 10})
    cloud.behaviour = CloudBehaviour(error_letter="n")
    await wait(hass, 11)
    assert coordinator.persistent
    assert link_state(coordinator) is ConnectionState.ERROR
    assert not coordinator.last_update_success
    cloud.behaviour = CloudBehaviour()
    await wait(hass, 11 + BACKOFF_SECONDS + 1)
    assert link_state(coordinator) is ConnectionState.CONNECTED
    assert cloud.sessions[-1].relaying


@pytest.mark.usefixtures("loaded")
async def test_rejected_resume_starts_reauth(
    hass: HomeAssistant, cloud: FakeCloud
) -> None:
    await pause(hass, duration={"seconds": 10})
    sessions = len(cloud.sessions)
    cloud.behaviour = CloudBehaviour(error_letter="a")
    await wait(hass, 11)
    assert any(
        flow["context"]["source"] == SOURCE_REAUTH
        for flow in hass.config_entries.flow.async_progress()
    )
    await wait(hass, 11 + BACKOFF_SECONDS + 1)
    assert len(cloud.sessions) == sessions + 1  # no retry after the panel said no


async def test_unload_drops_a_pending_resume(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    await pause(hass, duration={"minutes": 1})
    assert await hass.config_entries.async_unload(loaded.entry_id)
    sessions = len(cloud.sessions)
    await wait(hass, 61)
    assert len(cloud.sessions) == sessions
