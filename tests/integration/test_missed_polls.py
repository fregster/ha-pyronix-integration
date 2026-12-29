# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.pyronix_cloud import missed_polls
from custom_components.pyronix_cloud.missed_polls import (
    BUSY_LIMIT_SECONDS,
    TOLERATED_MISSES,
    MissedPolls,
)
from pyronix_cloud.testing.fake_cloud import CloudBehaviour

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    import pytest
    from pytest_homeassistant_custom_component.common import MockConfigEntry  # type: ignore[import-untyped]  # the HA test plugin ships no py.typed

    from pyronix_cloud.testing.fake_cloud import FakeCloud


def test_no_state_to_keep_before_the_first_success() -> None:
    polls = MissedPolls()
    assert not polls.failed()
    assert polls.missed == 1


def test_one_miss_is_tolerated_by_default() -> None:
    assert TOLERATED_MISSES == 1
    polls = MissedPolls()
    polls.succeeded()
    assert polls.failed()
    assert not polls.failed()
    assert not polls.failed()
    assert polls.missed == 3


def test_success_starts_the_count_again() -> None:
    polls = MissedPolls(tolerated=2)
    polls.succeeded()
    assert polls.failed()
    assert polls.failed()
    polls.succeeded()
    assert polls.missed == 0
    assert polls.failed()


def test_busy_keeps_the_state_until_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [100.0]
    monkeypatch.setattr(missed_polls, "monotonic", lambda: now[0])
    polls = MissedPolls()
    assert not polls.busy()  # no state to keep yet
    polls.succeeded()
    assert polls.busy()
    now[0] += BUSY_LIMIT_SECONDS
    assert polls.busy()
    assert polls.missed == 0
    now[0] += 1
    assert not polls.busy()
    polls.succeeded()
    assert polls.busy()


async def test_busy_panel_is_not_an_error(
    hass: HomeAssistant,
    cloud: FakeCloud,
    loaded: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    coordinator = loaded.runtime_data
    before = coordinator.data
    cloud.behaviour = CloudBehaviour(error_letter="b", error_stage="connect")
    for _ in range(3):
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success
    assert coordinator.data == before
    assert "Could not read the panel state" not in caplog.text
