# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Turn live updates on and off at runtime, and pause them for a set time.

Turning live updates on or off is saved in the entry's options, so it survives
a restart. A pause is not saved: it falls back to polling until it ends, and
live updates start again after a restart.
"""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import TYPE_CHECKING, Final

from homeassistant.core import callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    CONF_MODE,
    CONF_PAUSE_MINUTES,
    DEFAULT_PAUSE_MINUTES,
    DOMAIN,
    MODE_ON_DEMAND,
    MODE_PERSISTENT,
)

if TYPE_CHECKING:
    import asyncio
    from collections.abc import Callable
    from datetime import datetime

    from .coordinator import PyronixCoordinator

_LOGGER = logging.getLogger(__name__)

MAX_PAUSE: Final = timedelta(hours=24)
"""The longest pause; a longer one is better done by turning live updates off."""


class LiveControl:
    """Whether live updates are wanted, and until when they are paused."""

    def __init__(self, coordinator: PyronixCoordinator, *, enabled: bool) -> None:
        """Start with the saved mode and no pause.

        Args:
            coordinator: Switches between the live session and polling.
            enabled: Whether the entry is in persistent ("live updates") mode.
        """
        self._coordinator = coordinator
        self._enabled = enabled
        self._paused_until: datetime | None = None
        self._unsub_timer: Callable[[], None] | None = None
        self._resume_task: asyncio.Task[None] | None = None

    @property
    def enabled(self) -> bool:
        """Whether live updates are turned on, paused or not."""
        return self._enabled

    @property
    def live(self) -> bool:
        """Whether live updates are on and not paused."""
        return self._enabled and self._paused_until is None

    @property
    def paused_until(self) -> datetime | None:
        """When a pause ends, or None when not paused."""
        return self._paused_until

    @property
    def default_pause(self) -> timedelta:
        """The pause length set in the options (used by the pause button)."""
        options = self._coordinator.config_entry.options
        return timedelta(minutes=options.get(CONF_PAUSE_MINUTES, DEFAULT_PAUSE_MINUTES))

    async def async_turn_on(self) -> None:
        """Turn live updates on for good, ending any pause early."""
        self._enabled = True
        self._save(MODE_PERSISTENT)
        await self._async_resume()

    async def async_turn_off(self) -> None:
        """Turn live updates off for good and poll instead."""
        self._enabled = False
        self._clear_pause()
        self._save(MODE_ON_DEMAND)
        await self._coordinator.async_set_live(live=False)

    async def async_pause(self, duration: timedelta | None = None) -> None:
        """Poll instead of staying connected until ``duration`` has passed.

        Pausing again while paused sets a new end time.

        Args:
            duration: How long to pause; the options' pause length if None.

        Raises:
            ServiceValidationError: Live updates are off, or the duration is
                not between one second and 24 hours.
        """
        if not self._enabled:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="live_updates_off"
            )
        length = self.default_pause if duration is None else duration
        if not timedelta(seconds=1) <= length <= MAX_PAUSE:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_pause"
            )
        self._clear_pause()
        self._paused_until = dt_util.utcnow() + length
        self._unsub_timer = async_call_later(
            self._coordinator.hass, length, self._on_pause_end
        )
        _LOGGER.info("Live updates paused until %s", self._paused_until)
        self._coordinator.async_update_listeners()
        await self._coordinator.async_set_live(live=False)

    @callback
    def cancel(self) -> None:
        """Drop a pending pause end without reconnecting (on unload)."""
        unsub, self._unsub_timer = self._unsub_timer, None
        if unsub is not None:
            unsub()

    @callback
    def _on_pause_end(self, _now: datetime) -> None:
        """Resume live updates in a task tracked by the config entry."""
        self._unsub_timer = None
        coordinator = self._coordinator
        self._resume_task = coordinator.config_entry.async_create_background_task(
            coordinator.hass, self._async_resume(), "pyronix_cloud resume live"
        )

    async def _async_resume(self) -> None:
        """End any pause and reconnect the live session."""
        self._clear_pause()
        self._coordinator.async_update_listeners()
        await self._coordinator.async_set_live(live=True)

    def _clear_pause(self) -> None:
        """Forget the pause and its timer."""
        self.cancel()
        self._paused_until = None

    def _save(self, mode: str) -> None:
        """Store the connection mode, so a restart keeps it."""
        coordinator = self._coordinator
        entry = coordinator.config_entry
        coordinator.hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_MODE: mode}
        )
