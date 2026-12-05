from collections.abc import Callable
import json
from pathlib import Path

from homeassistant.config_entries import ConfigEntry, SOURCE_INTEGRATION_DISCOVERY
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import discovery_flow
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.typing import ConfigType

DOMAIN = "ir_humidifier"
PLATFORMS = [Platform.BUTTON, Platform.SENSOR, Platform.SWITCH]

# Broadlink RM3 remote entity ID in Home Assistant (adjust if renamed)
BROADLINK_REMOTE_ENTITY = "remote.broadlink_rm3"
CODES_FILE = Path("/config/broadlink_codes.json")

MIST_SEQUENCE = ["H", "M", "L"]
TIMER_SEQUENCE = ["10", "9", "8", "7", "6", "5", "4", "3", "2", "1", "0", "SC"]


def _load_codes_sync() -> dict[str, str]:
    with CODES_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


class HumidifierController:
    """Tracks humidifier state flags and sends IR commands via Broadlink RM3."""

    def __init__(self, hass: HomeAssistant, entry_id: str, codes: dict[str, str]) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self._codes = codes
        self.power = "OFF"
        self.mist = "OFF"
        self.timer = "OFF"
        self.sleep = "OFF"
        self.auto_humidity = True
        self._mist_step = -1
        self._listeners: list[Callable[[], None]] = []

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.entry_id)},
            name="무선 가습기",
            manufacturer="Broadlink RM3 IR",
            model="RM mini 3",
            suggested_area="거실",
        )

    def register_listener(self, callback: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(callback)

        def remove() -> None:
            if callback in self._listeners:
                self._listeners.remove(callback)

        return remove

    def notify(self) -> None:
        for callback in list(self._listeners):
            callback()

    def reset_off(self) -> None:
        """Reset all flags to OFF without sending an IR signal."""
        self.power = "OFF"
        self.mist = "OFF"
        self.timer = "OFF"
        self.sleep = "OFF"
        self._mist_step = -1
        self.notify()

    def set_on_flags(self) -> None:
        """Set flags to initial ON state without sending an IR signal."""
        self.power = "ON"
        self.mist = "M"
        self.timer = "OFF"
        self.sleep = "OFF"
        self._mist_step = -1
        self.notify()

    async def send_ir(self, action: str) -> None:
        code = self._codes.get(action)
        if not code:
            raise HomeAssistantError(f"등록되지 않은 가습기 IR 명령입니다: {action}")

        remote_state = self.hass.states.get(BROADLINK_REMOTE_ENTITY)
        if remote_state is None:
            raise HomeAssistantError(
                f"Broadlink RM3 엔티티({BROADLINK_REMOTE_ENTITY})를 찾을 수 없습니다."
            )
        if remote_state.state == "off":
            await self.hass.services.async_call(
                "remote",
                "turn_on",
                {"entity_id": BROADLINK_REMOTE_ENTITY},
                blocking=True,
            )

        try:
            await self.hass.services.async_call(
                "remote",
                "send_command",
                {
                    "entity_id": BROADLINK_REMOTE_ENTITY,
                    "command": f"b64:{code}",
                },
                blocking=True,
            )
        except Exception as err:
            raise HomeAssistantError(f"Broadlink RM3 IR 송신 오류: {err}") from err

    async def press_power(self) -> None:
        await self.send_ir("power")
        if self.power == "OFF":
            self.set_on_flags()
        else:
            self.reset_off()

    async def press_mist(self) -> None:
        await self.send_ir("mist")
        if self.power == "ON":
            self._mist_step = (self._mist_step + 1) % len(MIST_SEQUENCE)
            self.mist = MIST_SEQUENCE[self._mist_step]
            self.notify()

    async def press_timer(self) -> None:
        await self.send_ir("timer")
        if self.power == "ON":
            if self.timer not in TIMER_SEQUENCE:
                self.timer = "10"
            else:
                idx = TIMER_SEQUENCE.index(self.timer)
                self.timer = TIMER_SEQUENCE[(idx + 1) % len(TIMER_SEQUENCE)]
            self.notify()

    async def press_sleep(self) -> None:
        await self.send_ir("sleep")
        if self.power == "ON":
            self.sleep = "ON" if self.sleep == "OFF" else "OFF"
            self.notify()


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Trigger discovery flow if not already configured."""
    if not hass.config_entries.async_entries(DOMAIN):
        discovery_flow.async_create_flow(
            hass,
            DOMAIN,
            context={"source": SOURCE_INTEGRATION_DISCOVERY},
            data={"name": "무선 가습기"},
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up IR Humidifier from a config entry."""
    codes = await hass.async_add_executor_job(_load_codes_sync)
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = HumidifierController(hass, entry.entry_id, codes)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
