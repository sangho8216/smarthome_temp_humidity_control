from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, HumidifierController

BUTTONS = [
    ("power", "전원", "mdi:power", None),
    ("mist", "미스트", "mdi:air-humidifier", None),
    ("timer", "타이머", "mdi:timer-outline", None),
    ("sleep", "수면모드", "mdi:power-sleep", None),
    ("sync_off", "플래그 OFF 초기화 (신호 안 보냄)", "mdi:refresh", EntityCategory.CONFIG),
    ("sync_on", "플래그 ON(M) 동기화 (신호 안 보냄)", "mdi:check-circle-outline", EntityCategory.CONFIG),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up IR Humidifier buttons based on a config entry."""
    controller: HumidifierController = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        IrHumidifierButton(controller, action, label, icon, category)
        for action, label, icon, category in BUTTONS
    )


class IrHumidifierButton(ButtonEntity):
    """Representation of an IR Humidifier control button."""

    _attr_has_entity_name = True

    def __init__(
        self,
        controller: HumidifierController,
        action: str,
        label: str,
        icon: str,
        category: EntityCategory | None,
    ) -> None:
        self._controller = controller
        self._action = action
        self._attr_name = label
        self._attr_icon = icon
        self._attr_unique_id = f"ir_humidifier_{action}"
        self._attr_device_info = controller.device_info
        if category is not None:
            self._attr_entity_category = category

    async def async_press(self) -> None:
        """Handle button press."""
        if self._action == "power":
            await self._controller.press_power()
        elif self._action == "mist":
            await self._controller.press_mist()
        elif self._action == "timer":
            await self._controller.press_timer()
        elif self._action == "sleep":
            await self._controller.press_sleep()
        elif self._action == "sync_off":
            self._controller.reset_off()
        elif self._action == "sync_on":
            self._controller.set_on_flags()
