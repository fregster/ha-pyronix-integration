# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Button entities: read the panel now, and pause live updates."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from homeassistant.components.button import ButtonEntity

from .entity import PyronixEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import PyronixConfigEntry, PyronixCoordinator

# One press at a time; each one closes the panel session.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 - the platform signature HA calls
    entry: PyronixConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the refresh and pause buttons."""
    coordinator = entry.runtime_data
    async_add_entities(
        [RefreshButton(coordinator), PauseLiveUpdatesButton(coordinator)]
    )


class RefreshButton(PyronixEntity, ButtonEntity):
    """Reads the panel now instead of waiting for the next poll.

    It only reads, so it needs no access check. It stays available when the
    panel cannot be reached, to try again.
    """

    _attr_translation_key = "refresh"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the button."""
        super().__init__(coordinator, "refresh")

    @property
    @override
    def available(self) -> bool:
        """Always available."""
        return True

    @override
    async def async_press(self) -> None:
        """Read the panel state."""
        await self.coordinator.async_refresh()


class PauseLiveUpdatesButton(PyronixEntity, ButtonEntity):
    """Frees the panel for the HomeControl2 app for a while, then reconnects.

    Available only while live updates are turned on (paused or not).
    """

    _attr_translation_key = "pause_live_updates"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the button."""
        super().__init__(coordinator, "pause_live_updates")

    @property
    @override
    def available(self) -> bool:
        """Available while live updates are turned on."""
        return self.coordinator.live_control.enabled

    @override
    async def async_press(self) -> None:
        """Pause live updates for the options' pause length."""
        await self.coordinator.live_control.async_pause()
