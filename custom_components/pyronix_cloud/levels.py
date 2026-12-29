# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Set levels of a level-set panel: their names and Home Assistant arm modes."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from pyronix_cloud import AreaStatus

from .const import (
    CONF_LEVEL_MODES,
    DEFAULT_LEVEL_MODES,
    FORCE_ARM_MODES,
    MODE_NOT_USED,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.components.alarm_control_panel.const import (
        AlarmControlPanelState,
    )

    from pyronix_cloud import Area, PanelSnapshot

OFF_STATUSES: Final = frozenset(
    {AreaStatus.UNSET, AreaStatus.CAN_OVERRIDE, AreaStatus.CANNOT_SET}
)
"""Statuses of a level that is not set. A panel with a fault reports CanOverride."""


def level_areas(snapshot: PanelSnapshot) -> dict[str, Area]:
    """Return the in-use levels by letter, in letter order."""
    ordered = sorted(snapshot.areas.values(), key=lambda a: a.letter)
    return {area.letter: area for area in ordered if area.in_use}


def mode_names(options: Mapping[str, object]) -> dict[str, str]:
    """Return the mode name of each level letter, as saved or by default."""
    saved = options.get(CONF_LEVEL_MODES)
    chosen = saved if isinstance(saved, dict) else {}
    return {**DEFAULT_LEVEL_MODES, **chosen}


def level_modes(options: Mapping[str, object]) -> dict[str, AlarmControlPanelState]:
    """Return the arm mode of each level letter that has one."""
    return {
        letter: FORCE_ARM_MODES[name]
        for letter, name in mode_names(options).items()
        if name != MODE_NOT_USED
    }


def level_label(area: Area) -> str:
    """Return the panel's name of a level, or its letter if it has none."""
    return area.name or f"Level {area.letter}"
