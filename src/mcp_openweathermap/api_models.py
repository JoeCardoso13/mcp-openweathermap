"""Pydantic models for OpenWeatherMap API responses."""

from pydantic import BaseModel, Field


class WeatherCondition(BaseModel):
    """Weather condition description."""

    id: int = Field(..., description="Weather condition ID")
    main: str = Field(..., description="Group of weather parameters (Rain, Snow, etc.)")
    description: str = Field(..., description="Weather condition within the group")
    icon: str = Field(..., description="Weather icon ID")


class CurrentWeather(BaseModel):
    """Current weather data from One Call API."""

    dt: int = Field(..., description="Unix timestamp")
    sunrise: int | None = Field(None, description="Sunrise time, unix")
    sunset: int | None = Field(None, description="Sunset time, unix")
    temp: float = Field(..., description="Temperature")
    feels_like: float = Field(..., description="Feels-like temperature")
    pressure: int = Field(..., description="Atmospheric pressure, hPa")
    humidity: int = Field(..., description="Humidity, %")
    dew_point: float | None = Field(None, description="Dew point temperature")
    uvi: float | None = Field(None, description="UV index")
    clouds: int = Field(..., description="Cloudiness, %")
    visibility: int | None = Field(None, description="Visibility, metres")
    wind_speed: float = Field(..., description="Wind speed")
    wind_deg: int | None = Field(None, description="Wind direction, degrees")
    wind_gust: float | None = Field(None, description="Wind gust speed")
    weather: list[WeatherCondition] = Field(default_factory=list)


class DailyTemp(BaseModel):
    """Daily temperature breakdown."""

    day: float = Field(..., description="Day temperature")
    min: float = Field(..., description="Min daily temperature")
    max: float = Field(..., description="Max daily temperature")
    night: float = Field(..., description="Night temperature")
    eve: float = Field(..., description="Evening temperature")
    morn: float = Field(..., description="Morning temperature")


class DailyFeelsLike(BaseModel):
    """Daily feels-like temperature breakdown."""

    day: float = Field(..., description="Day feels-like")
    night: float = Field(..., description="Night feels-like")
    eve: float = Field(..., description="Evening feels-like")
    morn: float = Field(..., description="Morning feels-like")


class DailyForecast(BaseModel):
    """Daily forecast data."""

    dt: int = Field(..., description="Unix timestamp")
    sunrise: int | None = Field(None)
    sunset: int | None = Field(None)
    summary: str | None = Field(None, description="Human-readable summary of the day")
    temp: DailyTemp
    feels_like: DailyFeelsLike
    pressure: int = Field(..., description="Atmospheric pressure, hPa")
    humidity: int = Field(..., description="Humidity, %")
    dew_point: float | None = Field(None)
    wind_speed: float = Field(..., description="Wind speed")
    wind_deg: int | None = Field(None)
    wind_gust: float | None = Field(None)
    weather: list[WeatherCondition] = Field(default_factory=list)
    clouds: int = Field(..., description="Cloudiness, %")
    pop: float | None = Field(None, description="Probability of precipitation")
    rain: float | None = Field(None, description="Rain volume, mm")
    snow: float | None = Field(None, description="Snow volume, mm")
    uvi: float | None = Field(None, description="UV index")


class WeatherAlert(BaseModel):
    """National weather alert."""

    sender_name: str = Field(..., description="Alert source")
    event: str = Field(..., description="Alert event name")
    start: int = Field(..., description="Start time, unix")
    end: int = Field(..., description="End time, unix")
    description: str = Field(..., description="Alert description")
    tags: list[str] = Field(default_factory=list)


class OneCallResponse(BaseModel):
    """Response from the One Call API /onecall endpoint."""

    lat: float
    lon: float
    timezone: str
    timezone_offset: int
    current: CurrentWeather | None = None
    daily: list[DailyForecast] = Field(default_factory=list)
    alerts: list[WeatherAlert] = Field(default_factory=list)


class DaySummaryTemperature(BaseModel):
    """Temperature aggregation for a day."""

    min: float = Field(..., description="Minimum temperature")
    max: float = Field(..., description="Maximum temperature")
    afternoon: float = Field(..., description="Afternoon temperature")
    night: float = Field(..., description="Night temperature")
    evening: float = Field(..., description="Evening temperature")
    morning: float = Field(..., description="Morning temperature")


class DaySummaryWind(BaseModel):
    """Wind aggregation for a day."""

    max: "DaySummaryWindMax"


class DaySummaryWindMax(BaseModel):
    """Max wind data."""

    speed: float = Field(..., description="Max wind speed")
    direction: float = Field(..., description="Wind direction, degrees")


DaySummaryWind.model_rebuild()


class DaySummaryPrecipitation(BaseModel):
    """Precipitation aggregation."""

    total: float = Field(0.0, description="Total precipitation, mm")


class DaySummaryResponse(BaseModel):
    """Response from the /onecall/day_summary endpoint."""

    lat: float
    lon: float
    tz: str = Field(..., description="Timezone")
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    units: str = Field("standard")
    temperature: DaySummaryTemperature
    pressure: "DaySummaryPressure"
    humidity: "DaySummaryHumidity"
    wind: DaySummaryWind
    precipitation: DaySummaryPrecipitation


class DaySummaryPressure(BaseModel):
    """Pressure aggregation."""

    afternoon: float = Field(..., description="Afternoon pressure, hPa")


class DaySummaryHumidity(BaseModel):
    """Humidity aggregation."""

    afternoon: float = Field(..., description="Afternoon humidity, %")


DaySummaryResponse.model_rebuild()


class OverviewResponse(BaseModel):
    """Response from the /onecall/overview endpoint."""

    lat: float
    lon: float
    tz: str = Field(..., description="Timezone")
    date: str = Field(..., description="Date")
    units: str = Field("standard")
    weather_overview: str = Field(..., description="AI-generated weather overview text")


class GeocodingResult(BaseModel):
    """A single geocoding result."""

    name: str = Field(..., description="Location name")
    lat: float = Field(..., description="Latitude")
    lon: float = Field(..., description="Longitude")
    country: str = Field(..., description="Country code")
    state: str | None = Field(None, description="State (where available)")
