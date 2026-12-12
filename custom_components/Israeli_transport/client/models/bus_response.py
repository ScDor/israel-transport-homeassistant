"""Models for the bus arrivals response."""

from datetime import datetime

from pydantic import BaseModel, Field


class BusArrivalData(BaseModel):
    """Arrival times for one bus."""

    line_number: int = Field(alias="lineNumber")
    line_ref: int = Field(alias="lineRef")
    real_time_arrives_at: datetime = Field(alias="realTimeArrivalDate")
    real_time_arrives_in: float = Field(alias="realTimeArrivalFromNow")
    real_time_arrival_delay: int = Field(alias="realTimeArrivalDelay")
    is_real_time: bool = Field(alias="isRealTime")
    destination: str
    agency: str


class BusResponse(BaseModel):
    """Arrivals at a single station."""

    station_id: int = Field(alias="station")
    station_name: str = Field(alias="stationName")
    bus_data: list[BusArrivalData] = Field(alias="businformation")
