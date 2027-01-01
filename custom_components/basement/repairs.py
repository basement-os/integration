"""Repairs: finish an update with a restart."""

from homeassistant.components.repairs import ConfirmRepairFlow, RepairsFlow
from homeassistant.const import SERVICE_HOMEASSISTANT_RESTART
from homeassistant.core import DOMAIN as HOMEASSISTANT_DOMAIN
from homeassistant.core import HomeAssistant


class RestartFlow(ConfirmRepairFlow):
    """Ask for the restart."""

    async def async_step_confirm(self, user_input=None):
        """Restart after the confirmation."""
        if user_input is not None:
            await self.hass.services.async_call(HOMEASSISTANT_DOMAIN, SERVICE_HOMEASSISTANT_RESTART)
        return await super().async_step_confirm(user_input)


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict | None) -> RepairsFlow:
    """Return the only flow."""
    return RestartFlow()
