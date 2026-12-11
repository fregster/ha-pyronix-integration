# SPDX-FileCopyrightText: 2026 Paul Fryer
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers import instance_id

from custom_components.pyronix_cloud.const import DEVICE_ID_BYTES
from custom_components.pyronix_cloud.device_id import async_device_id, derive_device_id

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

INSTANCE = "0f1e2d3c4b5a69788796a5b4c3d2e1f0"
OTHER_INSTANCE = "00112233445566778899aabbccddeeff"


def test_same_inputs_give_the_same_id() -> None:
    assert derive_device_id(INSTANCE, "ABCDEFGH") == derive_device_id(
        INSTANCE, "ABCDEFGH"
    )


def test_id_is_hex_of_the_app_length() -> None:
    device_id = derive_device_id(INSTANCE, "ABCDEFGH")
    assert len(device_id) == 2 * DEVICE_ID_BYTES
    int(device_id, 16)


def test_id_differs_by_panel_and_instance() -> None:
    first = derive_device_id(INSTANCE, "ABCDEFGH")
    assert derive_device_id(INSTANCE, "HGFEDCBA") != first
    assert derive_device_id(OTHER_INSTANCE, "ABCDEFGH") != first


def test_id_does_not_reveal_the_instance() -> None:
    assert INSTANCE not in derive_device_id(INSTANCE, "ABCDEFGH")


async def test_uses_the_home_assistant_instance_id(hass: HomeAssistant) -> None:
    instance = await instance_id.async_get(hass)
    assert await async_device_id(hass, "ABCDEFGH") == derive_device_id(
        instance, "ABCDEFGH"
    )
