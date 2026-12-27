import os
import requests
from dotenv import load_dotenv
import json
from datetime import date
import pycountry
from babel.numbers import get_territory_currencies
from mcp.server import MCPServer

# Load environment variables from project root
load_dotenv()

# Get ExchangeRate-API key
API_KEY = os.getenv("EXCHANGE_RATE_API_KEY")

# Initialize MCP server
mcp = MCPServer("Currency MCP Server")

def get_country_currency(country_name: str) -> str:
    """Identify the current currency code for a country."""

    try:
        country = pycountry.countries.lookup(country_name)
        # Get the country's current currency using Babel
        today = date.today()
        currencies = get_territory_currencies(
            country.alpha_2,
            start_date=today,
            end_date=today,
            tender=True
        )
        if not currencies:
            raise ValueError(
                f"Error: No currency found for {country_name}"
            )
        return currencies[0]
    except LookupError:
        raise ValueError( f"Country not recognized: {country_name}")

# Tool 1: Identify departure and destination currencies
@mcp.tool("get_currency_code")
def get_currency_code(
    departure_country:str,
    destination_country:str
) -> str:
     """Identify currency codes for departure and destination countries."""
     try:
        departure_currency = get_country_currency(departure_country)
        destination_currency = get_country_currency(destination_country)

        result = {
            "departure_country": departure_country,
            "departure_currency": departure_currency,
            "destination_country": destination_country,
            "destination_currency": destination_currency
        }
        return json.dumps(result, indent=2)

     except ValueError as e:
        return f"Error: {str(e)}"
         

@mcp.tool("convert_currency")
def convert_currency(
    departure_currency: str,
    destination_currency: str,
    amount: float = 1000
) -> str:
    """Convert currencies and return forward and reverse exchange rates."""

    if not API_KEY:
        return "Error: ExchangeRate-API key not found."

    if amount <= 0:
        return "Error: Amount must be greater than zero."

    departure_currency = departure_currency.upper()
    destination_currency = destination_currency.upper()

    url = (
        f"https://v6.exchangerate-api.com/v6/"
        f"{API_KEY}/latest/{departure_currency}"
    )

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()

        if data.get("result") != "success":
            return (
                f"Exchange rate API error: "
                f"{data.get('error-type', 'Unknown error')}"
            )

        rates = data.get("conversion_rates", {})

        if destination_currency not in rates:
            return (
                f"Error: Exchange rate for "
                f"{destination_currency} not found."
            )

        # Get the forward exchange rate.
        forward_rate = rates[destination_currency]

        # Calculate the reverse exchange rate.
        reverse_rate = 1 / forward_rate

        # Calculate the converted amount.
        converted_amount = amount * forward_rate

        # Create a structured response with fixed JSON keys.
        result = {
            "departure_currency": departure_currency,
            "destination_currency": destination_currency,
            "original_amount": amount,
            "converted_amount": round(converted_amount, 2),
            "forward_rate": forward_rate,
            "reverse_rate": round(reverse_rate, 6),
            "conversion_date": data.get("time_last_update_utc")
        }

        return json.dumps(result, indent=2)

    except requests.exceptions.RequestException as e:
        return f"Network error while retrieving exchange rates: {e}"


if __name__ == "__main__":
    mcp.run(transport="stdio")