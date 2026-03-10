"""Tests for OpenWeatherMap API models."""

from mcp_openweathermap.api_models import (
    CurrentWeather,
    DailyForecast,
    DaySummaryResponse,
    GeocodingResult,
    OneCallResponse,
    OverviewResponse,
    WeatherCondition,
)


def test_weather_condition() -> None:
    data = {"id": 800, "main": "Clear", "description": "clear sky", "icon": "01d"}
    condition = WeatherCondition(**data)
    assert condition.main == "Clear"
    assert condition.description == "clear sky"


def test_current_weather() -> None:
    data = {
        "dt": 1700000000,
        "temp": 15.5,
        "feels_like": 14.0,
        "pressure": 1013,
        "humidity": 72,
        "clouds": 20,
        "wind_speed": 3.5,
        "weather": [{"id": 800, "main": "Clear", "description": "clear sky", "icon": "01d"}],
    }
    current = CurrentWeather(**data)
    assert current.temp == 15.5
    assert current.humidity == 72
    assert len(current.weather) == 1
    assert current.weather[0].main == "Clear"


def test_daily_forecast() -> None:
    data = {
        "dt": 1700000000,
        "temp": {"day": 18.0, "min": 12.0, "max": 20.0, "night": 13.0, "eve": 16.0, "morn": 14.0},
        "feels_like": {"day": 17.0, "night": 12.0, "eve": 15.0, "morn": 13.0},
        "pressure": 1015,
        "humidity": 65,
        "wind_speed": 4.2,
        "clouds": 30,
        "pop": 0.25,
        "weather": [
            {"id": 802, "main": "Clouds", "description": "scattered clouds", "icon": "03d"}
        ],
    }
    forecast = DailyForecast(**data)
    assert forecast.temp.min == 12.0
    assert forecast.temp.max == 20.0
    assert forecast.pop == 0.25


def test_onecall_response_minimal() -> None:
    data = {"lat": 51.5, "lon": -0.13, "timezone": "Europe/London", "timezone_offset": 0}
    response = OneCallResponse(**data)
    assert response.lat == 51.5
    assert response.daily == []
    assert response.alerts == []


def test_day_summary_response() -> None:
    data = {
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
    summary = DaySummaryResponse(**data)
    assert summary.date == "2025-01-15"
    assert summary.temperature.min == 5.0
    assert summary.precipitation.total == 2.3


def test_overview_response() -> None:
    data = {
        "lat": 51.5,
        "lon": -0.13,
        "tz": "Europe/London",
        "date": "2025-01-15",
        "units": "metric",
        "weather_overview": "Expect a cool day with partly cloudy skies.",
    }
    overview = OverviewResponse(**data)
    assert "cool day" in overview.weather_overview


def test_geocoding_result() -> None:
    data = {"name": "London", "lat": 51.5074, "lon": -0.1278, "country": "GB", "state": "England"}
    result = GeocodingResult(**data)
    assert result.name == "London"
    assert result.country == "GB"
    assert result.state == "England"


def test_geocoding_result_no_state() -> None:
    data = {"name": "Tokyo", "lat": 35.6762, "lon": 139.6503, "country": "JP"}
    result = GeocodingResult(**data)
    assert result.state is None
