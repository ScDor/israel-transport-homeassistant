"""Test bus response caching."""

from datetime import UTC, datetime, timedelta
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from custom_components.Israeli_transport.client import client


class TestBusCache(IsolatedAsyncioTestCase):
    """Exercise the client through bus requests."""

    def setUp(self) -> None:
        """Stub the clock and HTTP session."""
        self.clock = self.enterContext(patch.object(client, "datetime"))
        self.clock.now.return_value = datetime(2026, 1, 1, tzinfo=UTC)
        self.enterContext(patch.object(client, "encrypt_key", return_value="offline"))
        session = self.enterContext(patch.object(client, "async_get_clientsession"))
        self.get = session.return_value.get
        self.get.return_value.__aenter__.return_value.json = AsyncMock(
            return_value={"station": 1, "stationName": "Test", "businformation": []}
        )
        self.client = client.Client(Mock())

    async def test_cache_matches_station_and_ordered_lines(self) -> None:
        """Share equivalent IDs while preserving line order and duplicates."""
        first = await self.client.get_bus_data(1, [7, "3", 7])
        assert await self.client.get_bus_data("1", ["7", 3, "7"]) is first
        assert await self.client.get_bus_data(1, [3, 7, 7]) is not first
        assert await self.client.get_bus_data(1, [7, 3]) is not first
        assert await self.client.get_bus_data(2, [7, 3, 7]) is not first

    async def test_response_expires_only_after_sixty_seconds(self) -> None:
        """Keep responses through the exact expiry boundary."""
        first = await self.client.get_bus_data(1, [7])
        self.clock.now.return_value += timedelta(seconds=60)
        assert await self.client.get_bus_data(1, [7]) is first
        self.clock.now.return_value += timedelta(microseconds=1)
        assert await self.client.get_bus_data(1, [7]) is not first
        assert self.get.call_count == 2

    @patch.object(client, "MAX_CACHE_ITEMS", 4)
    async def test_full_cache_evicts_oldest_half_by_timestamp(self) -> None:
        """Evict the oldest entries regardless of insertion order."""
        start = self.clock.now.return_value
        # Lines 2 and 4 have the oldest timestamps despite insertion order.
        for line, seconds in enumerate([3, 0, 2, 1, 4], start=1):
            self.clock.now.return_value = start + timedelta(seconds=seconds)
            await self.client.get_bus_data(1, [line])

        self.get.reset_mock()
        for line in [1, 3, 5, 4, 2]:
            await self.client.get_bus_data(1, [line])
        fetched = [call.kwargs["params"]["lines"] for call in self.get.call_args_list]
        assert fetched == ["4", "2"]
