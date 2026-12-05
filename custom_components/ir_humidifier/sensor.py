from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, HumidifierController

SENSORS = [
    ("power_state", "전원 상태", "mdi:power-standby", "power"),
    ("mist_state", "미스트 설정값", "mdi:water-percent", "mist"),
    ("timer_state", "타이머 설정값", "mdi:timer-sand", "timer"),
    ("sleep_state", "수면모드 상태", "mdi:weather-night", "sleep"),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up IR Humidifier state sensors."""
    controller: HumidifierController = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        IrHumidifierSensor(controller, uid, label, icon, attr)
        for uid, label, icon, attr in SENSORS
    )


class IrHumidifierSensor(SensorEntity):
    """Sensor showing the current tracked flag of the IR Humidifier."""

    _attr_has_entity_name = True

    def __init__(
        self,
        controller: HumidifierController,
        uid: str,
        label: str,
        icon: str,
        attr: str,
    ) -> None:
        self._controller = controller
        self._attr_key = attr
        self._attr_name = label
        self._attr_icon = icon
        self._attr_unique_id = f"ir_humidifier_{uid}"
        self._attr_device_info = controller.device_info

    @property
    def native_value(self) -> str:
        return getattr(self._controller, self._attr_key)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._controller.register_listener(self._handle_state_update)
        )

    @callback
    def _handle_state_update(self) -> None:
        self.async_write_ha_state()
