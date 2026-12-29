from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util
from . import DOMAIN
from .schedule import STATES, evaluate


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(ScheduleSensor(entry, key) for key in
                       ("status", "next_off", "restore", "minutes", "checked"))


class ScheduleSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, entry, key):
        super().__init__(entry.runtime_data)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = {"identifiers": {(DOMAIN, entry.entry_id)},
                                  "name": f"Світло Коли · {entry.title}",
                                  "entry_type": "service"}
        if key == "status":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = [v for v in STATES.values() if v != "unknown"]
            self._attr_icon = "mdi:transmission-tower"
        elif key == "minutes":
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement = UnitOfTime.MINUTES
        else:
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if self.translation_key != "checked":
            self.async_on_remove(async_track_utc_time_change(self.hass, self._tick, second=0))

    @callback
    def _tick(self, now):
        self.async_write_ha_state()

    @property
    def native_value(self):
        days, checked = self.coordinator.data
        if self.translation_key == "checked":
            return checked
        result = evaluate(days, dt_util.utcnow())[self.translation_key]
        return None if result == "unknown" else result
