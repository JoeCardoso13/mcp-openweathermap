"""Tests for OpenWeatherMap MCP Server tools and skill resource."""

from unittest.mock import patch

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from mcp_openweathermap.api_client import OpenweathermapAPIError
from mcp_openweathermap.server import SKILL_CONTENT


class TestSkillResource:
    """Test the skill resource and server instructions."""

    @pytest.mark.asyncio
    async def test_initialize_returns_instructions(self, mcp_server):
        async with Client(mcp_server) as client:
            result = await client.initialize()
            assert result.instructions is not None
            assert "skill://openweathermap/usage" in result.instructions

    @pytest.mark.asyncio
    async def test_skill_resource_listed(self, mcp_server):
        async with Client(mcp_server) as client:
            resources = await client.list_resources()
            uris = [str(r.uri) for r in resources]
            assert "skill://openweathermap/usage" in uris

    @pytest.mark.asyncio
    async def test_skill_resource_readable(self, mcp_server):
        async with Client(mcp_server) as client:
            contents = await client.read_resource("skill://openweathermap/usage")
            text = contents[0].text if hasattr(contents[0], "text") else str(contents[0])
            assert "geocode" in text
            assert "get_forecast" in text

    @pytest.mark.asyncio
    async def test_skill_content_matches_constant(self, mcp_server):
        async with Client(mcp_server) as client:
            contents = await client.read_resource("skill://openweathermap/usage")
            text = contents[0].text if hasattr(contents[0], "text") else str(contents[0])
            assert text == SKILL_CONTENT


class TestToolListing:
    """Test that all tools are registered and discoverable."""

    @pytest.mark.asyncio
    async def test_all_tools_listed(self, mcp_server):
        async with Client(mcp_server) as client:
            tools = await client.list_tools()
            names = {t.name for t in tools}
            expected = {"geocode", "get_forecast", "get_historical_weather", "compare_weather"}
            assert expected == names


class TestGeocodeTool:
    """Test the geocode tool."""

    @pytest.mark.asyncio
    async def test_geocode(self, mcp_server, mock_client):
        async def mock_get_client(ctx=None):
            return mock_client

        with patch("mcp_openweathermap.server.get_client", mock_get_client):
            async with Client(mcp_server) as client:
                result = await client.call_tool("geocode", {"city": "London"})
        assert result is not None
        mock_client.geocode.assert_called_once_with("London")

    @pytest.mark.asyncio
    async def test_geocode_api_error(self, mcp_server, mock_client):
        mock_client.geocode.side_effect = OpenweathermapAPIError(401, "Invalid API key")

        async def mock_get_client(ctx=None):
            return mock_client

        with patch("mcp_openweathermap.server.get_client", mock_get_client):
            async with Client(mcp_server) as client:
                with pytest.raises(ToolError, match="401"):
                    await client.call_tool("geocode", {"city": "London"})


class TestGetForecastTool:
    """Test the get_forecast tool."""

    @pytest.mark.asyncio
    async def test_get_forecast(self, mcp_server, mock_client):
        async def mock_get_client(ctx=None):
            return mock_client

        with patch("mcp_openweathermap.server.get_client", mock_get_client):
            async with Client(mcp_server) as client:
                result = await client.call_tool("get_forecast", {"lat": 51.5, "lon": -0.13})
        assert result is not None
        mock_client.get_onecall.assert_called_once()
        mock_client.get_overview.assert_called_once()


class TestGetHistoricalWeatherTool:
    """Test the get_historical_weather tool."""

    @pytest.mark.asyncio
    async def test_get_historical(self, mcp_server, mock_client):
        async def mock_get_client(ctx=None):
            return mock_client

        with patch("mcp_openweathermap.server.get_client", mock_get_client):
            async with Client(mcp_server) as client:
                result = await client.call_tool(
                    "get_historical_weather",
                    {"lat": 51.5, "lon": -0.13, "date": "2025-01-15"},
                )
        assert result is not None
        mock_client.get_day_summary.assert_called_once()


class TestCompareWeatherTool:
    """Test the compare_weather tool."""

    @pytest.mark.asyncio
    async def test_compare_weather(self, mcp_server, mock_client):
        async def mock_get_client(ctx=None):
            return mock_client

        locations = [
            {"name": "London", "lat": 51.5, "lon": -0.13},
            {"name": "Paris", "lat": 48.85, "lon": 2.35},
        ]

        with patch("mcp_openweathermap.server.get_client", mock_get_client):
            async with Client(mcp_server) as client:
                result = await client.call_tool("compare_weather", {"locations": locations})
        assert result is not None
        assert mock_client.get_onecall.call_count == 2
