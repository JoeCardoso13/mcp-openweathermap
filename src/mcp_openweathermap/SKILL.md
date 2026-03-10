---
name: mcp-openweathermap-service
description: Provides knowledge of how to use MCP OpenWeatherMap most effectively. It's loaded into the agent's context when running the MCP.
---

## Tools

| Tool | Use when... |
|------|-------------|
| `geocode` | You have a city name and need lat/lon coordinates for other tools |
| `get_forecast` | You need current weather and/or an 8-day forecast for a location |
| `get_historical_weather` | You need weather data for a specific past date |
| `compare_weather` | You need to compare weather across 2+ cities side by side |

## Context Reuse

- Always call `geocode` first when the user provides city names — all other tools require lat/lon
- Cache geocode results within a conversation; don't re-geocode the same city
- `get_forecast` returns an `overview` field with a natural-language summary — use it directly rather than generating your own
- When comparing cities, gather coordinates via `geocode` for each city first, then pass them all to `compare_weather` in a single call

## Workflows

### 1. Weather Briefing
User asks "What's the weather like in London?"
1. `geocode` → "London" → get lat/lon
2. `get_forecast` with lat/lon → current conditions + 8-day forecast + overview
3. Present the overview and highlight notable conditions (extreme temps, rain, alerts)

### 2. Historical Lookup
User asks "What was the weather on January 15th 2025 in Paris?"
1. `geocode` → "Paris" → get lat/lon
2. `get_historical_weather` with lat/lon and date "2025-01-15"
3. Summarize temperature range, precipitation, and wind

### 3. City Comparison
User asks "Compare weather in Tokyo, Sydney, and New York"
1. `geocode` each city to get lat/lon (3 calls)
2. `compare_weather` with all 3 locations in one call
3. Present a side-by-side comparison highlighting differences in temperature, conditions, and precipitation chance

### 4. Trip Planning
User asks "Should I pack an umbrella for my trip to Barcelona next week?"
1. `geocode` → "Barcelona" → get lat/lon
2. `get_forecast` → check daily `pop` (precipitation probability) and `rain_mm` across the 8-day forecast
3. Advise based on precipitation likelihood

## Units

All tools default to `metric` (Celsius, m/s). Pass `units: "imperial"` for Fahrenheit/mph or `units: "standard"` for Kelvin. Use the same units consistently within a conversation.
