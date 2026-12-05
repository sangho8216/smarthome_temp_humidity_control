from typing import Any
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import DOMAIN, HumidifierController


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up IR Humidifier automation toggle switch."""
    controller: HumidifierController = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([IrHumidifierAutoSwitch(controller)])


class IrHumidifierAutoSwitch(SwitchEntity, RestoreEntity):
    """Switch to enable/disable automatic humidity control (<=40% ON, >50% OFF)."""

    _attr_has_entity_name = True
    _attr_name = "습도 자동 제어"
    _attr_icon = "mdi:auto-fix"
    _attr_unique_id = "ir_humidifier_auto_humidity"

    def __init__(self, controller: HumidifierController) -> None:
        self._controller = controller
        self._attr_device_info = controller.device_info

    @property
    def is_on(self) -> bool:
        return self._controller.auto_humidity

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._controller.auto_humidity = last_state.state == "on"

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._controller.auto_humidity = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._controller.auto_humidity = False
        self.async_write_ha_state()
