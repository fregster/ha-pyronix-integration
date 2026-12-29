# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Re-read the panel soon while an area is still setting (the exit delay).

Without this an on-demand entry shows "arming" until the next poll. A re-check
only reads the panel; it never sends a command.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from homeassistant.core import callback
from homeassistant.helpers.event import async_call_later

from pyronix_cloud import AreaStatus

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import datetime

    from pyronix_cloud import PanelSnapshot

    from .coordinator import PyronixCoordinator

RECHECK_SECONDS: Final = 20
MAX_RECHECKS: Final = 15
"""Re-checks in one exit delay; after that only the normal polls read the panel."""


class ArmingFollowUp:
    """Schedules early polls while the panel reports an area as setting."""

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Start with nothing scheduled."""
        self._coordinator = coordinator
        self._count = 0
        self._unsub: Callable[[], None] | None = None

    def check(self, snapshot: PanelSnapshot) -> None:
        """Schedule a re-check if ``snapshot`` is still setting, else stop."""
        setting = any(
            area.status is AreaStatus.SETTING for area in snapshot.areas.values()
        )
        if not setting or self._coordinator.persistent:  # live mode is pushed to
            self.cancel()
            self._count = 0
            return
        if self._unsub is None and self._count < MAX_RECHECKS:
            self._count += 1
            self._unsub = async_call_later(
                self._coordinator.hass, RECHECK_SECONDS, self._on_timer
            )

    def cancel(self) -> None:
        """Drop a scheduled re-check, if any."""
        unsub, self._unsub = self._unsub, None
        if unsub is not None:
            unsub()

    @callback
    def _on_timer(self, _now: datetime) -> None:
        """Poll in a task tracked by the config entry."""
        self._unsub = None
        coordinator = self._coordinator
        _ = coordinator.config_entry.async_create_background_task(
            coordinator.hass, coordinator.async_refresh(), "pyronix_cloud arming check"
        )
