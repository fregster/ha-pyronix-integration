# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""A fourth level (D), the mode mapping and disarm on a panel with a fault."""

from __future__ import annotations

from dataclasses import replace
import json
from typing import TYPE_CHECKING, Any

from homeassistant.components.alarm_control_panel.const import (
    AlarmControlPanelState as State,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
import pytest

from custom_components.pyronix_cloud.const import DOMAIN
from custom_components.pyronix_cloud.levels import level_modes, mode_names
from pyronix_cloud import AreaStatus, CommandNotConfirmedError
from pyronix_cloud.testing import dump
from pyronix_cloud.testing.fake_panel import PanelBehaviour

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.common import MockConfigEntry  # type: ignore[import-untyped]  # the HA test plugin ships no py.typed

    from pyronix_cloud import PanelSnapshot
    from pyronix_cloud.testing.fake_cloud import FakeCloud


def four_levels(unset_status: int = 0) -> list[str]:
    """Return a login dump with level D in use and the user allowed to set it."""
    result: list[str] = []
    for text in dump.login_dump():
        doc: dict[str, Any] = json.loads(text)
        if doc["type"] == "area":
            doc["SetType"] = "Level"
            for area in doc["Detail"]:
                if area["R"] <= 3:
                    area["V"] = unset_status
        if doc["type"] == "user":
            doc["SetAreas"] = {"Q": 4, "R": [0, 1, 2, 3]}
            doc["UnsetAreas"] = {"Q": 4, "R": [0, 1, 2, 3]}
        result.append(json.dumps(doc))
    return result


def state_of(hass: HomeAssistant, domain: str, key: str) -> str:
    found = er.async_get(hass).async_get_entity_id(
        domain, DOMAIN, f"{dump.PANEL_ID}_{key}"
    )
    assert found is not None
    state = hass.states.get(found)
    assert state is not None
    return state.state


async def call(hass: HomeAssistant, service: str) -> None:
    found = er.async_get(hass).async_get_entity_id(
        "alarm_control_panel", DOMAIN, f"{dump.PANEL_ID}_alarm"
    )
    await hass.services.async_call(
        "alarm_control_panel", service, {ATTR_ENTITY_ID: found}, blocking=True
    )


def sent(cloud: FakeCloud) -> list[bytes]:
    panel = cloud.sessions[-1].panel
    assert panel is not None
    return panel.received_commands


def test_default_mapping_includes_level_d() -> None:
    assert level_modes({})["D"] == State.ARMED_HOME


def test_saved_mapping_wins_and_none_is_left_out() -> None:
    options: dict[str, Any] = {"level_modes": {"A": "vacation", "B": "none"}}
    modes = level_modes(options)
    assert modes["A"] == State.ARMED_VACATION
    assert "B" not in modes
    assert mode_names(options)["D"] == "home"


@pytest.mark.parametrize("panel_behaviour", [PanelBehaviour(documents=four_levels())])
async def test_level_d_arms_shows_and_disarms(
    hass: HomeAssistant, cloud: FakeCloud, loaded: MockConfigEntry
) -> None:
    await call(hass, "alarm_arm_home")
    assert sent(cloud) == [bytes([0x2D, 0x01, 3])]
    await loaded.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state_of(hass, "alarm_control_panel", "alarm") == State.ARMED_HOME
    assert state_of(hass, "sensor", "set_level") == "Area D"
    await call(hass, "alarm_disarm")
    assert sent(cloud) == [bytes([0x2F, 0x01, 3])]
    assert state_of(hass, "sensor", "set_level") == "Unset"


@pytest.mark.parametrize("panel_behaviour", [PanelBehaviour(documents=four_levels(5))])
@pytest.mark.usefixtures("loaded")
async def test_disarmed_with_fault_sends_nothing(
    hass: HomeAssistant, cloud: FakeCloud
) -> None:
    assert state_of(hass, "alarm_control_panel", "alarm") == State.DISARMED
    await call(hass, "alarm_disarm")
    assert sent(cloud) == []
    assert state_of(hass, "sensor", "set_level") == "Unset"


@pytest.mark.parametrize("panel_behaviour", [PanelBehaviour(documents=four_levels())])
@pytest.mark.parametrize(
    "entry_options", [{"level_modes": {"A": "vacation", "B": "none"}}]
)
@pytest.mark.usefixtures("loaded")
async def test_remapped_levels(hass: HomeAssistant, cloud: FakeCloud) -> None:
    await call(hass, "alarm_arm_vacation")
    assert sent(cloud) == [bytes([0x2D, 0x01, 0])]


@pytest.mark.parametrize("panel_behaviour", [PanelBehaviour(documents=four_levels())])
async def test_options_list_levels_by_name_and_reject_duplicates(
    hass: HomeAssistant, loaded: MockConfigEntry
) -> None:
    form = await hass.config_entries.options.async_init(loaded.entry_id)
    schema = form["data_schema"]
    assert schema is not None
    keys = [str(key) for key in schema.schema]
    assert "Level D: Area D" in keys
    base = {
        "mode": "on_demand",
        "scan_interval": 2,
        "pause_minutes": 5,
        "arm_access": "anyone",
        "always_force_arm": False,
    }
    result = await hass.config_entries.options.async_configure(
        form["flow_id"], {**base, "Level D: Area D": "away"}
    )
    assert result["errors"] == {"base": "duplicate_mode"}
    result = await hass.config_entries.options.async_configure(
        form["flow_id"], {**base, "Level D: Area D": "vacation"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["level_modes"]["D"] == "vacation"


@pytest.mark.parametrize("panel_behaviour", [PanelBehaviour(documents=four_levels())])
@pytest.mark.usefixtures("hass")
async def test_disarm_accepts_a_level_left_unset_with_a_fault(
    loaded: MockConfigEntry, monkeypatch: pytest.MonkeyPatch
) -> None:
    coordinator = loaded.runtime_data
    before = coordinator.data
    for status, fails in ((AreaStatus.CAN_OVERRIDE, False), (AreaStatus.SET, True)):
        area = replace(before.areas[3], status=status)
        after = replace(before, areas={**before.areas, 3: area})

        async def unconfirmed(
            *_: object, snapshot: PanelSnapshot = after, **__: object
        ) -> None:
            msg = "not confirmed"
            raise CommandNotConfirmedError(msg, snapshot=snapshot)

        monkeypatch.setattr(coordinator.client, "disarm", unconfirmed)
        if fails:
            with pytest.raises(HomeAssistantError):
                await coordinator.async_disarm([3])
        else:
            await coordinator.async_disarm([3])
