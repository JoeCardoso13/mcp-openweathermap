"""
Smoke test: verify the LLM reads the skill resource and selects the correct tool.

Requires ANTHROPIC_API_KEY and OPENWEATHERMAP_API_KEY in environment.
"""

import os

import anthropic
import pytest
from fastmcp import Client

from mcp_openweathermap.server import mcp


def get_anthropic_client() -> anthropic.Anthropic:
    token = os.environ.get("ANTHROPIC_API_KEY")
    if not token:
        pytest.skip("ANTHROPIC_API_KEY not set")
    return anthropic.Anthropic(api_key=token)


async def get_server_context() -> dict:
    """Extract instructions, skill content, and tool definitions from the MCP server."""
    async with Client(mcp) as client:
        init = await client.initialize()
        instructions = init.instructions

        resources = await client.list_resources()
        skill_text = ""
        for r in resources:
            if "skill://" in str(r.uri):
                contents = await client.read_resource(str(r.uri))
                skill_text = contents[0].text if hasattr(contents[0], "text") else str(contents[0])

        tools_list = await client.list_tools()
        tools = []
        for t in tools_list:
            tool_def = {
                "name": t.name,
                "description": t.description or "",
                "input_schema": t.inputSchema,
            }
            tools.append(tool_def)

        return {
            "instructions": instructions,
            "skill": skill_text,
            "tools": tools,
        }


class TestSkillLLMInvocation:
    """Test that an LLM reads the skill and makes correct tool choices."""

    @pytest.mark.asyncio
    async def test_geocode_selected_for_coordinates_query(self):
        """When asked for city coordinates, the LLM should call geocode."""
        ctx = await get_server_context()
        client = get_anthropic_client()

        system = (
            f"You are an assistant.\n\n"
            f"## Server Instructions\n{ctx['instructions']}\n\n"
            f"## Skill Resource\n{ctx['skill']}"
        )

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": "What are the coordinates for Tokyo?"}],
            tools=[{"type": "custom", **t} for t in ctx["tools"]],
        )

        tool_calls = [b for b in response.content if b.type == "tool_use"]
        assert len(tool_calls) > 0, "LLM did not call any tool"
        assert tool_calls[0].name == "geocode"

    @pytest.mark.asyncio
    async def test_get_forecast_selected_for_weather_query(self):
        """When asked for the weather forecast, the LLM should call get_forecast."""
        ctx = await get_server_context()
        client = get_anthropic_client()

        system = (
            f"You are an assistant.\n\n"
            f"## Server Instructions\n{ctx['instructions']}\n\n"
            f"## Skill Resource\n{ctx['skill']}"
        )

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": "What's the weather forecast for London? lat=51.5, lon=-0.13"}],
            tools=[{"type": "custom", **t} for t in ctx["tools"]],
        )

        tool_calls = [b for b in response.content if b.type == "tool_use"]
        assert len(tool_calls) > 0, "LLM did not call any tool"
        assert tool_calls[0].name == "get_forecast"

    @pytest.mark.asyncio
    async def test_get_historical_weather_selected_for_past_date_query(self):
        """When asked for weather on a specific past date, the LLM should call get_historical_weather."""
        ctx = await get_server_context()
        client = get_anthropic_client()

        system = (
            f"You are an assistant.\n\n"
            f"## Server Instructions\n{ctx['instructions']}\n\n"
            f"## Skill Resource\n{ctx['skill']}"
        )

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": "What was the weather in Paris on 2025-01-15? lat=48.85, lon=2.35"}],
            tools=[{"type": "custom", **t} for t in ctx["tools"]],
        )

        tool_calls = [b for b in response.content if b.type == "tool_use"]
        assert len(tool_calls) > 0, "LLM did not call any tool"
        assert tool_calls[0].name == "get_historical_weather"

    @pytest.mark.asyncio
    async def test_compare_weather_selected_for_multi_city_query(self):
        """When asked to compare weather across cities, the LLM should call compare_weather."""
        ctx = await get_server_context()
        client = get_anthropic_client()

        system = (
            f"You are an assistant.\n\n"
            f"## Server Instructions\n{ctx['instructions']}\n\n"
            f"## Skill Resource\n{ctx['skill']}"
        )

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": "Compare the weather in New York (lat=40.71, lon=-74.01) and London (lat=51.5, lon=-0.13)"}],
            tools=[{"type": "custom", **t} for t in ctx["tools"]],
        )

        tool_calls = [b for b in response.content if b.type == "tool_use"]
        assert len(tool_calls) > 0, "LLM did not call any tool"
        assert tool_calls[0].name == "compare_weather"
