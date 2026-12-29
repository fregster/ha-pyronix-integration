# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Options flow for the connection mode, poll and pause times, and arm rules."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import OptionsFlowWithReload
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
import voluptuous as vol

from pyronix_cloud import SetType

from .access_form import access_errors, async_access_fields, async_access_options
from .const import (
    CONF_ALWAYS_FORCE_ARM,
    CONF_ARM_ACCESS,
    CONF_LEVEL_MODES,
    CONF_MODE,
    CONF_PAUSE_MINUTES,
    CONF_PIN,
    CONF_SCAN_INTERVAL,
    DEFAULT_LEVEL_MODES,
    DEFAULT_PAUSE_MINUTES,
    DEFAULT_SCAN_INTERVAL,
    FORCE_ARM_MODES,
    MAX_PAUSE_MINUTES,
    MAX_SCAN_INTERVAL,
    MIN_PAUSE_MINUTES,
    MIN_SCAN_INTERVAL,
    MODE_NOT_USED,
    MODE_ON_DEMAND,
    MODE_PERSISTENT,
    ArmAccess,
)
from .levels import level_areas, level_label, mode_names

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigFlowResult


class PyronixOptionsFlow(OptionsFlowWithReload):
    """Choose the connection mode, poll interval and who may arm and disarm."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show and save the options; the entry reloads when they change."""
        saved = self.config_entry.options
        errors: dict[str, str] = {}
        coordinator = getattr(self.config_entry, "runtime_data", None)
        snapshot = coordinator.data if coordinator is not None else None
        # Form field of each level, labelled with the panel's own name for it.
        fields = (
            {
                letter: f"Level {letter}: {level_label(area)}"
                for letter, area in level_areas(snapshot).items()
            }
            if snapshot is not None and snapshot.set_type is SetType.LEVEL
            else {}
        )
        names = mode_names(saved)
        if user_input is not None:
            errors = access_errors(user_input, saved)
            chosen = {
                letter: user_input.get(field, names.get(letter, MODE_NOT_USED))
                for letter, field in fields.items()
            }
            used = [name for name in chosen.values() if name != MODE_NOT_USED]
            if len(used) != len(set(used)):
                errors["base"] = "duplicate_mode"
            if not errors:
                access = await async_access_options(self.hass, user_input, saved)
                levels = {**names, **chosen}
                changed = (
                    {CONF_LEVEL_MODES: levels} if levels != DEFAULT_LEVEL_MODES else {}
                )
                return self.async_create_entry(
                    data={
                        CONF_MODE: user_input[CONF_MODE],
                        CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                        CONF_PAUSE_MINUTES: int(user_input[CONF_PAUSE_MINUTES]),
                        **access,
                        CONF_ALWAYS_FORCE_ARM: user_input[CONF_ALWAYS_FORCE_ARM],
                        **changed,
                    }
                )
        schema = vol.Schema(
            {
                vol.Required(CONF_MODE, default=MODE_ON_DEMAND): SelectSelector(
                    SelectSelectorConfig(
                        options=[MODE_ON_DEMAND, MODE_PERSISTENT],
                        mode=SelectSelectorMode.LIST,
                        translation_key=CONF_MODE,
                    )
                ),
                vol.Required(
                    CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL,
                        max=MAX_SCAN_INTERVAL,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="min",
                    )
                ),
                vol.Required(
                    CONF_PAUSE_MINUTES, default=DEFAULT_PAUSE_MINUTES
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_PAUSE_MINUTES,
                        max=MAX_PAUSE_MINUTES,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="min",
                    )
                ),
                # An entry from before the access option shows what it does now.
                **await async_access_fields(
                    self.hass, {CONF_ARM_ACCESS: ArmAccess.ANYONE, **saved}
                ),
                vol.Required(CONF_ALWAYS_FORCE_ARM, default=False): BooleanSelector(),
            }
        )
        schema = schema.extend(
            {
                vol.Required(
                    field, default=names.get(letter, MODE_NOT_USED)
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[*FORCE_ARM_MODES, MODE_NOT_USED],
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key="level_mode",
                    )
                )
                for letter, field in fields.items()
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema,  # type: ignore[arg-type,unused-ignore]  # probatio on HA >= 2026.3
                {k: v for k, v in (user_input or saved).items() if k != CONF_PIN},
            ),
            errors=errors,
        )
