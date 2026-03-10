"""Unit tests for the OpenWeatherMap API client."""

import os
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio

from mcp_openweathermap.api_client import OpenweathermapAPIError, OpenweathermapClient


@pytest_asyncio.fixture
async def mock_client():
    """Create an OpenweathermapClient with mocked session."""
    client = OpenweathermapClient(api_key="test_key")
    client._session = AsyncMock()
    yield client
    await client.close()


class TestClientInitialization:
    """Test client creation and configuration."""

    def test_init_with_explicit_key(self):
        client = OpenweathermapClient(api_key="explicit_key")
        assert client.api_key == "explicit_key"

    def test_init_with_env_var(self):
        os.environ["OPENWEATHERMAP_API_KEY"] = "env_key"
        try:
            client = OpenweathermapClient()
            assert client.api_key == "env_key"
        finally:
            del os.environ["OPENWEATHERMAP_API_KEY"]

    def test_init_without_key_raises(self):
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("OPENWEATHERMAP_API_KEY", None)
            with pytest.raises(ValueError, match="OPENWEATHERMAP_API_KEY is required"):
                OpenweathermapClient()

    def test_custom_timeout(self):
        client = OpenweathermapClient(api_key="key", timeout=60.0)
        assert client.timeout == 60.0

    @pytest.mark.asyncio
    async def test_context_manager(self):
        async with OpenweathermapClient(api_key="test") as client:
            assert client._session is not None
        assert client._session is None


class TestClientMethods:
    """Test API client methods with mocked responses."""

    @pytest.mark.asyncio
    async def test_geocode(self, mock_client):
        mock_response = [
            {"name": "London", "lat": 51.5074, "lon": -0.1278, "country": "GB", "state": "England"}
        ]
        with patch.object(mock_client, "_request", return_value=mock_response):
            result = await mock_client.geocode("London")
        assert len(result) == 1
        assert result[0].name == "London"

    @pytest.mark.asyncio
    async def test_get_onecall(self, mock_client):
        mock_response = {
            "lat": 51.5,
            "lon": -0.13,
            "timezone": "Europe/London",
            "timezone_offset": 0,
        }
        with patch.object(mock_client, "_request", return_value=mock_response):
            result = await mock_client.get_onecall(51.5, -0.13)
        assert result.timezone == "Europe/London"

    @pytest.mark.asyncio
    async def test_get_day_summary(self, mock_client):
        mock_response = {
            "lat": 51.5,
            "lon": -0.13,
            "tz": "Europe/London",
            "date": "2025-01-15",
            "units": "metric",
            "temperature": {
                "min": 5.0,
                "max": 10.0,
                "afternoon": 9.0,
                "night": 6.0,
                "evening": 7.0,
                "morning": 5.5,
            },
            "pressure": {"afternoon": 1020.0},
            "humidity": {"afternoon": 80.0},
            "wind": {"max": {"speed": 5.5, "direction": 220.0}},
            "precipitation": {"total": 2.3},
        }
        with patch.object(mock_client, "_request", return_value=mock_response):
            result = await mock_client.get_day_summary(51.5, -0.13, "2025-01-15")
        assert result.date == "2025-01-15"
        assert result.temperature.min == 5.0

    @pytest.mark.asyncio
    async def test_get_overview(self, mock_client):
        mock_response = {
            "lat": 51.5,
            "lon": -0.13,
            "tz": "Europe/London",
            "date": "2025-01-15",
            "units": "metric",
            "weather_overview": "Expect a cool day.",
        }
        with patch.object(mock_client, "_request", return_value=mock_response):
            result = await mock_client.get_overview(51.5, -0.13)
        assert "cool day" in result.weather_overview


class TestErrorHandling:
    """Test error handling for API errors."""

    @pytest.mark.asyncio
    async def test_401_unauthorized(self, mock_client):
        with patch.object(
            mock_client,
            "_request",
            side_effect=OpenweathermapAPIError(401, "Invalid API key"),
        ):
            with pytest.raises(OpenweathermapAPIError) as exc_info:
                await mock_client.geocode("London")
            assert exc_info.value.status == 401

    @pytest.mark.asyncio
    async def test_429_rate_limit(self, mock_client):
        with patch.object(
            mock_client,
            "_request",
            side_effect=OpenweathermapAPIError(429, "Rate limit exceeded"),
        ):
            with pytest.raises(OpenweathermapAPIError) as exc_info:
                await mock_client.geocode("London")
            assert exc_info.value.status == 429

    def test_error_string_representation(self):
        err = OpenweathermapAPIError(401, "Unauthorized", {"id": "auth_error"})
        assert "401" in str(err)
        assert "Unauthorized" in str(err)
        assert err.details == {"id": "auth_error"}
