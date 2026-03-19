"""
Core tools integration tests.

Tests OpenWeatherMap API client methods with real API calls.
Chain: geocode("London") -> lat/lon -> get_onecall, get_day_summary, get_overview
"""

from datetime import datetime, timedelta

import pytest

from mcp_openweathermap.api_client import OpenweathermapAPIError, OpenweathermapClient

# London coordinates for direct use if geocode works
LONDON_LAT = 51.5074
LONDON_LON = -0.1278


async def has_onecall_access(client: OpenweathermapClient) -> bool:
    """Check if the API key has One Call 3.0 access (requires subscription)."""
    try:
        await client.get_onecall(LONDON_LAT, LONDON_LON)
        return True
    except OpenweathermapAPIError as e:
        if e.status in (401, 403):
            return False
        raise


class TestGeocode:
    """Test geocoding endpoint."""

    @pytest.mark.asyncio
    async def test_geocode_london(self, client: OpenweathermapClient):
        results = await client.geocode("London")
        assert len(results) > 0
        london = results[0]
        assert london.name == "London"
        assert london.country == "GB"
        assert abs(london.lat - LONDON_LAT) < 0.5
        assert abs(london.lon - LONDON_LON) < 0.5
        print(f"Geocoded London: lat={london.lat}, lon={london.lon}, country={london.country}")


class TestGetOnecall:
    """Test One Call 3.0 current + forecast endpoint."""

    @pytest.mark.asyncio
    async def test_get_onecall(self, client: OpenweathermapClient):
        if not await has_onecall_access(client):
            pytest.skip("One Call 3.0 not available on current plan")

        result = await client.get_onecall(LONDON_LAT, LONDON_LON)
        assert abs(result.lat - LONDON_LAT) < 0.5
        assert abs(result.lon - LONDON_LON) < 0.5
        assert result.timezone is not None
        assert result.current is not None
        assert result.current.temp is not None
        assert len(result.daily) > 0
        print(f"Current temp: {result.current.temp}, daily forecasts: {len(result.daily)}")


class TestGetDaySummary:
    """Test One Call 3.0 day summary endpoint."""

    @pytest.mark.asyncio
    async def test_get_day_summary(self, client: OpenweathermapClient):
        if not await has_onecall_access(client):
            pytest.skip("One Call 3.0 not available on current plan")

        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        result = await client.get_day_summary(LONDON_LAT, LONDON_LON, date=yesterday)
        assert abs(result.lat - LONDON_LAT) < 0.5
        assert abs(result.lon - LONDON_LON) < 0.5
        assert result.date == yesterday
        assert result.temperature is not None
        assert result.temperature.min <= result.temperature.max
        print(f"Day summary for {yesterday}: min={result.temperature.min}, max={result.temperature.max}")


class TestGetOverview:
    """Test One Call 3.0 AI overview endpoint."""

    @pytest.mark.asyncio
    async def test_get_overview(self, client: OpenweathermapClient):
        if not await has_onecall_access(client):
            pytest.skip("One Call 3.0 not available on current plan")

        result = await client.get_overview(LONDON_LAT, LONDON_LON)
        assert abs(result.lat - LONDON_LAT) < 0.5
        assert abs(result.lon - LONDON_LON) < 0.5
        assert result.weather_overview is not None
        assert len(result.weather_overview) > 0
        print(f"Overview: {result.weather_overview[:100]}...")
