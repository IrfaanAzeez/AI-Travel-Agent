import os
import requests
from dotenv import load_dotenv
from mcp.server import MCPServer
from collections import defaultdict, Counter
from datetime import datetime, timezone, timedelta

# Load environment variables from .env file
load_dotenv()

# Get OpenWeather API key from environment variables
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

# Initialize MCP server
mcp = MCPServer ("Weather MCP Server")

# Tool 1: Get current weather

@mcp.tool("get_current_weather")
def get_current_weather(city: str, country: str) -> dict:
    """
    Get Current Weather information for a given city and country.
    """
    if not OPENWEATHER_API_KEY:
        return {
            "error": "OpenWeather API key not found"
        }

    url = "https://api.openweathermap.org/data/2.5/weather"

    params = {
        "q": f"{city},{country}",
        "appid": OPENWEATHER_API_KEY,
        "units": "metric"
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()

        data = response.json()

        temperature = data["main"]["temp"]
        feels_like = data["main"]["feels_like"]
        humidity = data["main"]["humidity"]
        description = data["weather"][0]["description"]

        return {
            "city": city,
            "country": country,
            "temperature": temperature,
            "feels_like": feels_like,
            "conditions": description,
            "humidity": humidity
        }

    except requests.exceptions.HTTPError as e:
        return {
            "error": f"Weather API error: {e.response.status_code}. Check the city and country names."
        }

    except requests.exceptions.RequestException as e:
        return {
            "error": f"Network error while retrieving weather: {e}"
        }

    except (KeyError, IndexError, ValueError):
        return {
            "error": "Unexpected weather data received from the API."
        }


# Tool 2: Get weather forecast
@mcp.tool("get_weather_forecast")

def get_weather_forecast(city: str, country:str) -> str:
    """
    Get Weather Forecast information for a given city and country.
    """
    if not OPENWEATHER_API_KEY:
        return "Error: OpenWeather API key not found"

    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {
        "q": f"{city},{country}",
        "appid": OPENWEATHER_API_KEY,
        "units": "metric"
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        # Get the city's timezone offset in seconds
        timezone_offset = data["city"]["timezone"]

        # Group forecast data by local calendar day
        daily_data = defaultdict(lambda: {
            "temperatures": [],
            "humidity": [],
            "conditions": []
        })

        for item in data["list"]:

             # Convert forecast timestamp to the city's local time
            local_time = (
                datetime.fromtimestamp(item["dt"], tz=timezone.utc)
                + timedelta(seconds=timezone_offset)
            )

            forecast_date = local_time.date().isoformat()

            temperature = item["main"]["temp"]
            humidity = item["main"]["humidity"]
            condition = item["weather"][0]["description"]

            daily_data[forecast_date]["temperatures"].append(temperature)
            daily_data[forecast_date]["humidity"].append(humidity)
            daily_data[forecast_date]["conditions"].append(condition)

        # Calculate daily summaries
        forecast_results = []

        for forecast_date, values in daily_data.items():
            temperatures = values["temperatures"]
            humidity_values = values["humidity"]
            conditions = values["conditions"]

            min_temp = min(temperatures)
            max_temp = max(temperatures)
            avg_temp = sum(temperatures) / len(temperatures)
            avg_humidity = sum(humidity_values) / len(humidity_values)

            # Find the most frequently occurring condition
            most_common_condition = Counter(conditions).most_common(1)[0][0]

            forecast_results.append(
                f"Date: {forecast_date}\n"
                f"Minimum Temperature: {min_temp:.1f}°C\n"
                f"Maximum Temperature: {max_temp:.1f}°C\n"
                f"Average Temperature: {avg_temp:.1f}°C\n"
                f"Average Humidity: {avg_humidity:.1f}%\n"
                f"Main Conditions: {most_common_condition}"
            )

        return(
             f"5-Day Weather Forecast for {city}, {country}:\n\n"
            + "\n\n".join(forecast_results)  
        )

    except requests.exceptions.HTTPError as e:
        return f"Forecast API error: {e.response.status_code}. Check the city, country, and API key."
    except requests.exceptions.RequestException as e:
        return f"Network error while retrieving forecast: {e}"
    except (KeyError, IndexError, ValueError):
        return "Error: Unexpected forecast data received from the API."


# Start MCP server
if __name__ == "__main__":
   mcp.run(transport="stdio")
