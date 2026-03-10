"""OpenWeatherMap MCP Server - FastMCP Implementation."""

import logging
import os
import sys
from datetime import UTC, datetime
from importlib.resources import files

from fastmcp import Context, FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from mcp_openweathermap.api_client import OpenweathermapAPIError, OpenweathermapClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("mcp_openweathermap")

logger.info("OpenWeatherMap server module loading...")

SKILL_CONTENT = files("mcp_openweathermap").joinpath("SKILL.md").read_text()

mcp = FastMCP(
    "OpenWeatherMap",
    instructions=(
        "Before using tools, read the skill://openweathermap/usage resource "
        "for tool selection guidance and workflow patterns."
    ),
)

_client: OpenweathermapClient | None = None


async def get_client(ctx: Context | None = None) -> OpenweathermapClient:
    """Get or create the API client instance."""
    global _client
    if _client is None:
        api_key = os.environ.get("OPENWEATHERMAP_API_KEY")
        if not api_key:
            msg = "OPENWEATHERMAP_API_KEY environment variable is required"
            if ctx:
                await ctx.error(msg)
            raise ValueError(msg)
        _client = OpenweathermapClient(api_key=api_key)
    return _client


@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    """Health check endpoint for monitoring."""
    return JSONResponse({"status": "healthy", "service": "mcp-openweathermap"})


# ============================================================================
# Tools
# ============================================================================


def _format_timestamp(ts: int) -> str:
    """Convert a unix timestamp to ISO 8601 string."""
    return datetime.fromtimestamp(ts, tz=UTC).isoformat()


@mcp.tool()
async def geocode(
    city: str,
    ctx: Context | None = None,
) -> list[dict]:
    """Resolve a city name to geographic coordinates (latitude/longitude).

    Use this when you have a city name and need lat/lon for other weather tools.
    Supports formats like "London", "London,GB", "New York,NY,US".

    Args:
        city: City name, optionally with state code and country code separated by commas
        ctx: MCP context

    Returns:
        List of matching locations with name, lat, lon, country, and state
    """
    client = await get_client(ctx)
    try:
        results = await client.geocode(city)
        return [r.model_dump() for r in results]
    except OpenweathermapAPIError as e:
        if ctx:
            await ctx.error(f"API error: {e.message}")
        raise


@mcp.tool()
async def get_forecast(
    lat: float,
    lon: float,
    units: str = "metric",
    ctx: Context | None = None,
) -> dict:
    """Get the current weather and 8-day daily forecast for a location, with an AI-generated overview.

    Returns current conditions, daily forecasts (temperature, humidity, wind, precipitation,
    weather description), any active weather alerts, and a natural-language weather overview.

    Args:
        lat: Latitude (-90 to 90)
        lon: Longitude (-180 to 180)
        units: Units of measurement - "metric" (Celsius, m/s), "imperial" (Fahrenheit, mph), or "standard" (Kelvin, m/s). Default: metric
        ctx: MCP context

    Returns:
        Current weather, 8-day forecast, alerts, and weather overview
    """
    client = await get_client(ctx)
    try:
        onecall = await client.get_onecall(lat, lon, units=units, exclude="minutely,hourly")
        overview = await client.get_overview(lat, lon, units=units)

        unit_label = {"metric": "°C", "imperial": "°F", "standard": "K"}.get(units, "")

        daily_formatted = []
        for day in onecall.daily:
            entry: dict = {
                "date": _format_timestamp(day.dt),
                "temp_min": f"{day.temp.min}{unit_label}",
                "temp_max": f"{day.temp.max}{unit_label}",
                "humidity": f"{day.humidity}%",
                "wind_speed": day.wind_speed,
                "clouds": f"{day.clouds}%",
                "pop": f"{int((day.pop or 0) * 100)}%",
                "weather": day.weather[0].description if day.weather else "N/A",
            }
            if day.summary:
                entry["summary"] = day.summary
            if day.rain:
                entry["rain_mm"] = day.rain
            if day.snow:
                entry["snow_mm"] = day.snow
            daily_formatted.append(entry)

        result: dict = {
            "location": {"lat": onecall.lat, "lon": onecall.lon, "timezone": onecall.timezone},
            "overview": overview.weather_overview,
            "daily_forecast": daily_formatted,
        }

        if onecall.current:
            result["current"] = {
                "temp": f"{onecall.current.temp}{unit_label}",
                "feels_like": f"{onecall.current.feels_like}{unit_label}",
                "humidity": f"{onecall.current.humidity}%",
                "wind_speed": onecall.current.wind_speed,
                "clouds": f"{onecall.current.clouds}%",
                "weather": (
                    onecall.current.weather[0].description if onecall.current.weather else "N/A"
                ),
                "uvi": onecall.current.uvi,
            }

        if onecall.alerts:
            result["alerts"] = [
                {
                    "event": alert.event,
                    "sender": alert.sender_name,
                    "start": _format_timestamp(alert.start),
                    "end": _format_timestamp(alert.end),
                    "description": alert.description,
                }
                for alert in onecall.alerts
            ]

        return result

    except OpenweathermapAPIError as e:
        if ctx:
            await ctx.error(f"API error: {e.message}")
        raise


@mcp.tool()
async def get_historical_weather(
    lat: float,
    lon: float,
    date: str,
    units: str = "metric",
    ctx: Context | None = None,
) -> dict:
    """Get aggregated weather data for a specific past date.

    Returns temperature (min/max/morning/afternoon/evening/night), pressure,
    humidity, wind, and precipitation totals for the given date.

    Args:
        lat: Latitude (-90 to 90)
        lon: Longitude (-180 to 180)
        date: Date in YYYY-MM-DD format (from 1979-01-02 onwards)
        units: Units of measurement - "metric", "imperial", or "standard". Default: metric
        ctx: MCP context

    Returns:
        Aggregated weather data for the date
    """
    client = await get_client(ctx)
    try:
        summary = await client.get_day_summary(lat, lon, date, units=units)

        unit_label = {"metric": "°C", "imperial": "°F", "standard": "K"}.get(units, "")

        return {
            "location": {"lat": summary.lat, "lon": summary.lon, "timezone": summary.tz},
            "date": summary.date,
            "temperature": {
                "min": f"{summary.temperature.min}{unit_label}",
                "max": f"{summary.temperature.max}{unit_label}",
                "morning": f"{summary.temperature.morning}{unit_label}",
                "afternoon": f"{summary.temperature.afternoon}{unit_label}",
                "evening": f"{summary.temperature.evening}{unit_label}",
                "night": f"{summary.temperature.night}{unit_label}",
            },
            "pressure_hpa": summary.pressure.afternoon,
            "humidity_pct": summary.humidity.afternoon,
            "wind": {
                "max_speed": summary.wind.max.speed,
                "direction_deg": summary.wind.max.direction,
            },
            "precipitation_mm": summary.precipitation.total,
        }

    except OpenweathermapAPIError as e:
        if ctx:
            await ctx.error(f"API error: {e.message}")
        raise


@mcp.tool()
async def compare_weather(
    locations: list[dict],
    units: str = "metric",
    ctx: Context | None = None,
) -> list[dict]:
    """Compare current weather and forecasts across multiple cities.

    Each location must include "lat" and "lon" keys, and optionally a "name" label.
    Use the geocode tool first to resolve city names to coordinates.

    Args:
        locations: List of locations, each with "lat" (float), "lon" (float), and optional "name" (str). Example: [{"name": "London", "lat": 51.5, "lon": -0.13}, {"name": "Paris", "lat": 48.85, "lon": 2.35}]
        units: Units of measurement - "metric", "imperial", or "standard". Default: metric
        ctx: MCP context

    Returns:
        List of weather summaries, one per location, for side-by-side comparison
    """
    client = await get_client(ctx)
    unit_label = {"metric": "°C", "imperial": "°F", "standard": "K"}.get(units, "")

    results = []
    for loc in locations:
        lat = loc["lat"]
        lon = loc["lon"]
        name = loc.get("name", f"{lat},{lon}")

        try:
            onecall = await client.get_onecall(lat, lon, units=units, exclude="minutely,hourly")

            entry: dict = {"name": name, "lat": lat, "lon": lon, "timezone": onecall.timezone}

            if onecall.current:
                entry["current"] = {
                    "temp": f"{onecall.current.temp}{unit_label}",
                    "feels_like": f"{onecall.current.feels_like}{unit_label}",
                    "humidity": f"{onecall.current.humidity}%",
                    "wind_speed": onecall.current.wind_speed,
                    "clouds": f"{onecall.current.clouds}%",
                    "weather": (
                        onecall.current.weather[0].description if onecall.current.weather else "N/A"
                    ),
                }

            if onecall.daily:
                tomorrow = onecall.daily[1] if len(onecall.daily) > 1 else onecall.daily[0]
                entry["tomorrow"] = {
                    "temp_min": f"{tomorrow.temp.min}{unit_label}",
                    "temp_max": f"{tomorrow.temp.max}{unit_label}",
                    "weather": tomorrow.weather[0].description if tomorrow.weather else "N/A",
                    "pop": f"{int((tomorrow.pop or 0) * 100)}%",
                }

            if onecall.alerts:
                entry["alerts"] = [a.event for a in onecall.alerts]

            results.append(entry)

        except OpenweathermapAPIError as e:
            results.append({"name": name, "error": e.message})

    return results


# ============================================================================
# Resources
# ============================================================================


@mcp.resource("skill://openweathermap/usage")
def skill_usage() -> str:
    """Usage guide for the OpenWeatherMap MCP server tools."""
    return SKILL_CONTENT


# ============================================================================
# Entrypoints
# ============================================================================

app = mcp.http_app()

if __name__ == "__main__":
    logger.info("Running in stdio mode")
    mcp.run()
