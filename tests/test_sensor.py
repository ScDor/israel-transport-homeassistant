"""Arrival selection and details exposed by the bus sensor."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from custom_components.Israeli_transport.client.client import Client
from custom_components.Israeli_transport.client.models.bus_response import (
    BusArrivalData,
    BusResponse,
)
from custom_components.Israeli_transport.sensor import IsraeliTransportSensor


def arrival(line: int, seconds: int, *, live: bool) -> BusArrivalData:
    return BusArrivalData(
        lineNumber=line,
        lineRef=line,
        realTimeArrivalDate=datetime(2026, 12, 12, 10, tzinfo=UTC),
        realTimeArrivalFromNow=seconds,
        realTimeArrivalDelay=0,
        isRealTime=live,
        destination="Central Station",
        agency="Egged",
    )


def make_sensor(
    *updates: list[BusArrivalData], only_real_time: bool
) -> IsraeliTransportSensor:
    client = AsyncMock(spec=Client)
    client.get_bus_data.side_effect = [
        BusResponse(station=123, stationName="Market", businformation=rows)
        for rows in updates
    ]
    return IsraeliTransportSensor(client, "Market", 123, [5, 8], only_real_time)


@pytest.mark.asyncio
async def test_live_only_sensor_clears_previous_eta_and_refreshes_details() -> None:
    sensor = make_sensor(
        [arrival(5, 120, live=True)],
        [arrival(8, 230, live=False)],
        only_real_time=True,
    )
    await sensor.async_update()
    assert sensor.native_value == 2

    await sensor.async_update(no_throttle=True)

    assert sensor.available
    assert sensor.native_value is None
    assert sensor.extra_state_attributes == {
        "station_id": 123,
        "bus_lines": ["5", "8"],
        "real_time_data": False,
        "next_buses": [
            {
                "line": 8,
                "real_time": False,
                "eta_minutes": 4,
                "destination": "Central Station",
            },
        ],
    }


@pytest.mark.asyncio
async def test_earliest_scheduled_eta_is_used_when_no_live_bus_is_available() -> None:
    sensor = make_sensor(
        [arrival(5, 360, live=False), arrival(8, 155, live=False)],
        only_real_time=False,
    )

    await sensor.async_update()

    assert sensor.available
    assert sensor.native_value == 3
    assert sensor.extra_state_attributes["real_time_data"] is False


@pytest.mark.asyncio
async def test_live_eta_takes_priority_but_details_include_both_buses() -> None:
    sensor = make_sensor(
        [arrival(5, 60, live=False), arrival(8, 300, live=True)],
        only_real_time=False,
    )

    await sensor.async_update()

    assert sensor.native_value == 5
    assert sensor.extra_state_attributes["real_time_data"] is True
    assert sensor.extra_state_attributes["next_buses"] == [
        {
            "line": 5,
            "real_time": False,
            "eta_minutes": 1,
            "destination": "Central Station",
        },
        {
            "line": 8,
            "real_time": True,
            "eta_minutes": 5,
            "destination": "Central Station",
        },
    ]


@pytest.mark.asyncio
async def test_empty_response_clears_previous_arrivals() -> None:
    sensor = make_sensor([arrival(5, 120, live=True)], [], only_real_time=False)
    await sensor.async_update()
    assert sensor.native_value == 2

    await sensor.async_update(no_throttle=True)

    assert sensor.available
    assert sensor.native_value is None
    assert sensor.extra_state_attributes == {
        "station_id": 123,
        "bus_lines": ["5", "8"],
        "real_time_data": False,
        "next_buses": [],
    }
