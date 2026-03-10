"""Async HTTP client for OpenWeatherMap API."""

import os
from typing import Any

import aiohttp
from aiohttp import ClientError

from .api_models import (
    DaySummaryResponse,
    GeocodingResult,
    OneCallResponse,
    OverviewResponse,
)


class OpenweathermapAPIError(Exception):
    """Exception raised for OpenWeatherMap API errors."""

    def __init__(self, status: int, message: str, details: dict[str, Any] | None = None) -> None:
        self.status = status
        self.message = message
        self.details = details
        super().__init__(f"OpenWeatherMap API Error {status}: {message}")


class OpenweathermapClient:
    """Async client for OpenWeatherMap API."""

    BASE_URL = "https://api.openweathermap.org"

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.environ.get("OPENWEATHERMAP_API_KEY")
        if not self.api_key:
            raise ValueError("OPENWEATHERMAP_API_KEY is required")
        self.timeout = timeout
        self._session: aiohttp.ClientSession | None = None

    async def __aenter__(self) -> "OpenweathermapClient":
        await self._ensure_session()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()

    async def _ensure_session(self) -> None:
        if not self._session:
            headers = {
                "User-Agent": "mcp-server-openweathermap/0.1.0",
                "Accept": "application/json",
            }
            self._session = aiohttp.ClientSession(
                headers=headers, timeout=aiohttp.ClientTimeout(total=self.timeout)
            )

    async def close(self) -> None:
        """Close the HTTP session."""
        if self._session:
            await self._session.close()
            self._session = None

    async def _request(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make a GET request to the OpenWeatherMap API."""
        await self._ensure_session()
        url = f"{self.BASE_URL}{path}"

        request_params: dict[str, Any] = {"appid": self.api_key}
        if params:
            request_params.update({k: v for k, v in params.items() if v is not None})

        try:
            if not self._session:
                raise RuntimeError("Session not initialized")

            async with self._session.get(url, params=request_params) as response:
                result = await response.json()

                if response.status >= 400:
                    error_msg = "Unknown error"
                    if isinstance(result, dict):
                        error_msg = result.get("message", str(result))
                    raise OpenweathermapAPIError(response.status, error_msg, result)

                return result

        except ClientError as e:
            raise OpenweathermapAPIError(500, f"Network error: {str(e)}") from e

    # ========================================================================
    # Geocoding
    # ========================================================================

    async def geocode(self, city: str, limit: int = 5) -> list[GeocodingResult]:
        """Resolve a city name to lat/lon coordinates."""
        data = await self._request("/geo/1.0/direct", params={"q": city, "limit": limit})
        if not isinstance(data, list):
            return []
        return [GeocodingResult(**item) for item in data]

    # ========================================================================
    # One Call API 3.0
    # ========================================================================

    async def get_onecall(
        self,
        lat: float,
        lon: float,
        units: str = "metric",
        exclude: str | None = None,
    ) -> OneCallResponse:
        """Get current weather and 8-day forecast."""
        data = await self._request(
            "/data/3.0/onecall",
            params={"lat": lat, "lon": lon, "units": units, "exclude": exclude},
        )
        return OneCallResponse(**data)

    async def get_day_summary(
        self,
        lat: float,
        lon: float,
        date: str,
        units: str = "metric",
    ) -> DaySummaryResponse:
        """Get daily aggregation for a specific past date (YYYY-MM-DD)."""
        data = await self._request(
            "/data/3.0/onecall/day_summary",
            params={"lat": lat, "lon": lon, "date": date, "units": units},
        )
        return DaySummaryResponse(**data)

    async def get_overview(
        self,
        lat: float,
        lon: float,
        units: str = "metric",
        date: str | None = None,
    ) -> OverviewResponse:
        """Get AI-generated weather overview."""
        data = await self._request(
            "/data/3.0/onecall/overview",
            params={"lat": lat, "lon": lon, "units": units, "date": date},
        )
        return OverviewResponse(**data)
