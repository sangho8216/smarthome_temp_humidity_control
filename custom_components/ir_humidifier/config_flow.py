from typing import Any
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

DOMAIN = "ir_humidifier"


class IrHumidifierConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for IR Humidifier."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step when added manually."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(title="무선 가습기", data={})

        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    async def async_step_integration_discovery(
        self, discovery_info: dict[str, Any]
    ) -> ConfigFlowResult:
        """Handle automatic discovery on the Integrations page."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": "무선 가습기"}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm adding the discovered IR Humidifier."""
        if user_input is not None:
            return self.async_create_entry(title="무선 가습기", data={})

        self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": "무선 가습기"},
        )
