# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
"""Derive the stable device ID this Home Assistant sends to the cloud for a panel.

Some alarm companies must approve each new device ID before the cloud lets it
in. A random ID per setup attempt would need a fresh approval every time the
user closed the form and started again, so the ID is derived from Home
Assistant's instance ID and the panel's System ID instead. The instance ID is
hashed, so it never leaves this machine.
"""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING, Final

from homeassistant.helpers import instance_id

from .const import DEVICE_ID_BYTES, DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_CONTEXT: Final = f"{DOMAIN}:device_id:v1"


def derive_device_id(instance: str, panel_id: str) -> str:
    """Return the device ID for ``panel_id`` on the given instance, as hex.

    Args:
        instance: Home Assistant's instance ID.
        panel_id: The panel's normalised System ID.
    """
    material = f"{_CONTEXT}\n{instance}\n{panel_id}".encode()
    return hashlib.sha256(material).digest()[:DEVICE_ID_BYTES].hex()


async def async_device_id(hass: HomeAssistant, panel_id: str) -> str:
    """Return this Home Assistant's device ID for ``panel_id``.

    Args:
        hass: The Home Assistant instance.
        panel_id: The panel's normalised System ID.
    """
    return derive_device_id(await instance_id.async_get(hass), panel_id)
