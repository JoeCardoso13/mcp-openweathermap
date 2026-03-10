"""Shared fixtures for unit tests."""

from unittest.mock import AsyncMock

import pytest

from mcp_openweathermap.api_models import (
    DaySummaryHumidity,
    DaySummaryPrecipitation,
    DaySummaryPressure,
    DaySummaryResponse,
    DaySummaryTemperature,
    DaySummaryWind,
    DaySummaryWindMax,
    GeocodingResult,
    OneCallResponse,
    OverviewResponse,
)
from mcp_openweathermap.server import mcp


@pytest.fixture
def mcp_server():
    """Return the MCP server instance."""
    return mcp


@pytest.fixture
def mock_client():
    """Create a mock API client with OpenWeatherMap methods."""
    client = AsyncMock()

    client.geocode = AsyncMock(
        return_value=[
            GeocodingResult(name="London", lat=51.5074, lon=-0.1278, country="GB", state="England"),
        ]
    )

    client.get_onecall = AsyncMock(
        return_value=OneCallResponse(
            lat=51.5074,
            lon=-0.1278,
            timezone="Europe/London",
            timezone_offset=0,
        )
    )

    client.get_day_summary = AsyncMock(
        return_value=DaySummaryResponse(
            lat=51.5074,
            lon=-0.1278,
            tz="Europe/London",
            date="2025-01-15",
            units="metric",
            temperature=DaySummaryTemperature(
                min=5.0, max=10.0, afternoon=9.0, night=6.0, evening=7.0, morning=5.5
            ),
            pressure=DaySummaryPressure(afternoon=1020.0),
            humidity=DaySummaryHumidity(afternoon=80.0),
            wind=DaySummaryWind(max=DaySummaryWindMax(speed=5.5, direction=220.0)),
            precipitation=DaySummaryPrecipitation(total=2.3),
        )
    )

    client.get_overview = AsyncMock(
        return_value=OverviewResponse(
            lat=51.5074,
            lon=-0.1278,
            tz="Europe/London",
            date="2025-01-15",
            units="metric",
            weather_overview="Expect a cool day with partly cloudy skies.",
        )
    )

    return client
