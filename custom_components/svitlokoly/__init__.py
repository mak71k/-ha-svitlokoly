from datetime import timedelta
import logging
from homeassistant.const import Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .source import fetch

DOMAIN = "svitlokoly"
PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass, entry):
    async def update():
        group = entry.data["group"]
        try:
            rows, checked = await fetch(async_get_clientsession(hass), entry.data["region"], group)
        except ConnectionError as err:
            raise UpdateFailed(str(err)) from err
        return rows.get(group, {}), checked

    entry.runtime_data = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name=DOMAIN, config_entry=entry,
        update_method=update, update_interval=timedelta(minutes=5))
    await entry.runtime_data.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
