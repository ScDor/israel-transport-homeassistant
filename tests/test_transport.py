"""Exercise the platform without a running Home Assistant or transport service."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.Israeli_transport import sensor
from custom_components.Israeli_transport.client import client
from custom_components.Israeli_transport.client.models.bus_response import BusResponse

SAMPLE = Path(client.__file__).parent / "sample_data" / "bus.json"
pytestmark = pytest.mark.asyncio


async def test_request_and_cache() -> None:
    """Parse the bundled payload and reuse it across equivalent input types."""
    session = MagicMock()
    response = session.get.return_value.__aenter__.return_value
    response.json = AsyncMock(return_value=json.loads(SAMPLE.read_text()))
    with patch.object(client, "async_get_clientsession", return_value=session):
        api = client.Client(MagicMock())

    result = await api.get_bus_data(24068, [40])
    assert result.station_id == 24068
    assert result.bus_data[0].line_number == 40
    assert await api.get_bus_data("24068", ["40"]) is result
    session.get.assert_called_once()
    assert session.get.call_args.kwargs["params"] == {"station": "24068", "lines": "40"}


async def test_platform() -> None:
    """Preserve YAML setup, line normalization, IDs and live arrival details."""
    entry = {
        "name": "Stop",
        "station_id": 24068,
        "bus_lines": [42, "40", 40],
        "only_real_time": False,
    }
    config = sensor.PLATFORM_SCHEMA(
        {"platform": "Israeli_transport", "stations": [entry]}
    )
    add = MagicMock()
    data = json.loads(SAMPLE.read_text())
    data["businformation"] = data["businformation"][:1]
    api = AsyncMock()
    api.get_bus_data.return_value = BusResponse.model_validate(data)
    with patch.object(sensor, "Client", return_value=api):
        await sensor.async_setup_platform(MagicMock(), config, add)

    (entity,), update = add.call_args.args
    assert update is True
    assert entity.unique_id == "israeli_transport_bus_24068_40_42"
    await entity.async_update()
    api.get_bus_data.assert_awaited_once_with(station=24068, lines=["40", "42"])
    assert entity.available
    assert entity.native_value == 2
    assert entity.extra_state_attributes["real_time_data"] is True
    assert entity.extra_state_attributes["next_buses"][0]["eta_minutes"] == 2


async def test_empty_and_failure() -> None:
    """Distinguish a valid empty response from an unavailable service."""
    api = AsyncMock()
    api.get_bus_data.return_value = BusResponse(
        station=24068, stationName="Stop", businformation=[]
    )
    entity = sensor.IsraeliTransportSensor(
        api, "Stop", 24068, [40], only_real_time=False
    )
    await entity.async_update()
    assert entity.available
    assert entity.extra_state_attributes is not None
    assert entity.extra_state_attributes["next_buses"] == []
    api.get_bus_data.side_effect = TimeoutError("offline")
    await entity.async_update(no_throttle=True)
    assert not entity.available
    assert entity.native_value is None
    assert entity.extra_state_attributes is not None
    assert entity.extra_state_attributes["error"] == "offline"
