# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Switch entity that turns live updates on and off, and pauses them."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, override

from homeassistant.components.switch import SwitchEntity

from .entity import PyronixEntity

if TYPE_CHECKING:
    from datetime import timedelta

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import PyronixConfigEntry, PyronixCoordinator

# One mode change at a time; each one opens or closes the panel session.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 - the platform signature HA calls
    entry: PyronixConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the live updates switch."""
    async_add_entities([LiveUpdatesSwitch(entry.runtime_data)])


class LiveUpdatesSwitch(PyronixEntity, SwitchEntity):
    """On while the live session is wanted and not paused; off while polling.

    Turning it on ends a pause early. It stays available when the panel cannot
    be reached, so live updates can always be turned off.
    """

    _attr_translation_key = "live_updates"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the switch."""
        super().__init__(coordinator, "live_updates")

    @property
    @override
    def available(self) -> bool:
        """Always available: it controls the connection itself."""
        return True

    @property
    @override
    def is_on(self) -> bool:
        """Whether live updates are on and not paused."""
        return self.coordinator.live_control.live

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn live updates on, or end a pause."""
        await self.coordinator.live_control.async_turn_on()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn live updates off and poll instead."""
        await self.coordinator.live_control.async_turn_off()

    async def async_pause(self, duration: timedelta | None = None) -> None:
        """Handle ``pyronix_cloud.pause_live_updates``.

        Args:
            duration: How long to pause; the options' pause length if None.
        """
        await self.coordinator.live_control.async_pause(duration)
