import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from . import DOMAIN
from .regions import REGIONS
from .source import fetch


class ScheduleFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            self.region = user_input["region"]
            try:
                rows, _ = await fetch(async_get_clientsession(self.hass), self.region)
            except ConnectionError:
                errors["base"] = "cannot_connect"
            else:
                if rows:
                    self.groups = sorted(rows, key=lambda g: tuple(map(int, g.split("."))))
                    return await self.async_step_group()
                errors["base"] = "no_data"
        return self.async_show_form(step_id="user", errors=errors, data_schema=vol.Schema({
            vol.Required("region"): vol.In({k: v[0] for k, v in REGIONS.items()})}))

    async def async_step_group(self, user_input=None):
        if user_input is not None:
            group = user_input["group"]
            await self.async_set_unique_id(f"{self.region}_{group}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=f"{REGIONS[self.region][0]} · {group}",
                data={"region": self.region, "group": group})
        return self.async_show_form(step_id="group", data_schema=vol.Schema({
            vol.Required("group"): vol.In(self.groups)}))
