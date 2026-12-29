# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Sensor entities for the panel link, its age, pauses and faults."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory

from pyronix_cloud import SetType

from .const import ConnectionState
from .entity import PyronixEntity
from .levels import OFF_STATUSES, level_areas, level_label

if TYPE_CHECKING:
    from datetime import datetime

    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import PyronixConfigEntry, PyronixCoordinator

# Read-only: entities only read the coordinator's state.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 - the platform signature HA calls
    entry: PyronixConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the connection state, live updates resume and faults sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ConnectionStateSensor(coordinator),
            LiveUpdatesResumeSensor(coordinator),
            FaultsSensor(coordinator),
            LastUpdatedSensor(coordinator),
        ]
    )
    if coordinator.data.set_type is SetType.LEVEL:
        async_add_entities([SetLevelSensor(coordinator)])


class ConnectionStateSensor(PyronixEntity, SensorEntity):
    """The state of the link to the panel: idle, connecting, connected or error.

    Disabled by default: in on-demand mode it changes on every poll. It stays
    available when the panel cannot be reached, to show the error.
    """

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "connection_state"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the sensor."""
        super().__init__(coordinator, "connection_state")
        self._attr_options = [state.value for state in ConnectionState]

    @property
    @override
    def available(self) -> bool:
        """Always available: "error" is the state worth seeing."""
        return True

    @property
    @override
    def native_value(self) -> str:
        """The coordinator's link state."""
        return self.coordinator.connection_state.value


class LiveUpdatesResumeSensor(PyronixEntity, SensorEntity):
    """When paused live updates start again; unknown when not paused.

    It stays available when the panel cannot be reached, like the switch.
    """

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "live_updates_resume"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the sensor."""
        super().__init__(coordinator, "live_updates_resume")

    @property
    @override
    def available(self) -> bool:
        """Always available: the pause does not depend on the panel."""
        return True

    @property
    @override
    def native_value(self) -> datetime | None:
        """The end of the current pause."""
        return self.coordinator.live_control.paused_until


class FaultsSensor(PyronixEntity, SensorEntity):
    """How many faults the panel reports, panel-wide and per area.

    The ``faults`` attribute lists each fault text once.
    """

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "faults"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the sensor."""
        super().__init__(coordinator, "faults")

    @property
    @override
    def native_value(self) -> int:
        """Panel faults plus the faults of every area."""
        snapshot = self.snapshot
        area_faults = sum(len(area.faults) for area in snapshot.areas.values())
        return len(snapshot.faults) + area_faults

    @property
    @override
    def extra_state_attributes(self) -> dict[str, list[str]]:
        """The fault texts, without the repeats across areas."""
        snapshot = self.snapshot
        texts = [fault.text for fault in snapshot.faults]
        texts += [text for area in snapshot.areas.values() for text in area.faults]
        return {"faults": list(dict.fromkeys(texts))}


class LastUpdatedSensor(PyronixEntity, SensorEntity):
    """When the panel state was last received.

    It stays available when the panel cannot be reached, to show how old the
    last state is.
    """

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "last_updated"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the sensor."""
        super().__init__(coordinator, "last_updated")

    @property
    @override
    def available(self) -> bool:
        """Always available: the age matters most when polls fail."""
        return True

    @property
    @override
    def native_value(self) -> datetime | None:
        """The time of the last successful read, command or push."""
        return self.coordinator.last_received


class SetLevelSensor(PyronixEntity, SensorEntity):
    """The panel's name of the level that is set, or "Unset"."""

    _attr_translation_key = "set_level"

    def __init__(self, coordinator: PyronixCoordinator) -> None:
        """Create the sensor."""
        super().__init__(coordinator, "set_level")

    @property
    @override
    def native_value(self) -> str:
        """The first level that is not off."""
        return next(
            (
                level_label(area)
                for area in level_areas(self.snapshot).values()
                if area.status not in OFF_STATUSES
            ),
            "Unset",
        )
