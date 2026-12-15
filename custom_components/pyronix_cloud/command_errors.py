# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Translate library errors into Home Assistant's translated exceptions."""

from __future__ import annotations

from typing import Final

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed

from pyronix_cloud import (
    AccessDeniedError,
    AuthenticationError,
    CommandInProgressError,
    CommandNotConfirmedError,
    NotConnectedError,
    NotPermittedError,
    PanelBusyError,
    PyronixError,
    SetRefusedError,
)

from .const import DOMAIN

AUTH_ERRORS: Final = (AuthenticationError, AccessDeniedError)
"""Errors that mean the stored credentials no longer work."""

_COMMAND_ERRORS: Final[tuple[tuple[type[PyronixError], str], ...]] = (
    (NotPermittedError, "not_permitted"),
    (CommandNotConfirmedError, "command_not_confirmed"),
    (CommandInProgressError, "command_in_progress"),
    (NotConnectedError, "not_connected"),
    (AuthenticationError, "auth_failed"),
    (AccessDeniedError, "auth_failed"),
    (PanelBusyError, "panel_busy"),
)


def update_failed(err: PyronixError) -> UpdateFailed:
    """Return the translated UpdateFailed for a failed session."""
    return UpdateFailed(
        translation_domain=DOMAIN,
        translation_key="update_failed",
        translation_placeholders={"error": type(err).__name__},
    )


def command_error(err: PyronixError) -> HomeAssistantError:
    """Return the translated HomeAssistantError for a failed arm or disarm."""
    if isinstance(err, SetRefusedError):
        return HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="arm_refused",
            translation_placeholders={"area": err.area.name, "reason": err.reason},
        )
    key = next(
        (key for kind, key in _COMMAND_ERRORS if isinstance(err, kind)),
        "command_failed",
    )
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={"error": type(err).__name__},
    )
