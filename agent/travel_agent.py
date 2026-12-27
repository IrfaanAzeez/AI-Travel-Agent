import asyncio
import os
import sys
import json
from pathlib import Path
from datetime import date, timedelta

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.mcp import MCPAdapter
from langchain.agents import create_agent


# --------------------------------------------------
# 1. Reusable function for running the travel agent
# --------------------------------------------------


async def run_travel_agent(
    departure_country: str,
    departure_city: str,
    departure_date: str,
    destination_city: str,
    destination_country: str,
    amount: float = 1000,
) -> str:

    # Find the project root directory.
    project_root = Path(__file__).resolve().parent.parent

    # Load API keys from the project's .env file.
    load_dotenv(project_root / ".env")

    api_key = os.getenv("GEMINI_API_KEY")
    flight_scout_api_key = os.getenv("FLIGHT_SCOUT_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in .env")

    if not flight_scout_api_key:
        raise ValueError("FLIGHT_SCOUT_API_KEY not found in .env")

    # Initialize the Gemini model.
    model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite", google_api_key=api_key
    )

    # Configure the three MCP servers.
    config = {
        "mcpServers": {
            "weather": {
                "command": sys.executable,
                "args": [
                    str(project_root / "mcp-servers" / "weather-mcp" / "server.py")
                ],
            },
            "currency": {
                "command": sys.executable,
                "args": [
                    str(project_root / "mcp-servers" / "currency-mcp" / "server.py")
                ],
            },
            "news": {
                "command": sys.executable,
                "args": [str(project_root / "mcp-servers" / "news-mcp" / "server.py")],
            },
            "traveltype": {"url": "https://mcp.traveltype.app"},
            "flight-scout": {
                "url": "https://www.flightscout.fly/mcp",
                "headers": {"X-API-Key": flight_scout_api_key},
            },
        }
    }

    # Connect to the MCP servers.
    async with MCPAdapter(config) as adapter:
        tools = await adapter.list_tools()

        print(f"Connected to {len(tools)} MCP tools.")

        # Create the LangChain agent.
        agent = create_agent(
            model=model,
            tools=tools,
            system_prompt=(
                "You are an AI travel assistant. "
                "Use the available MCP tools to answer travel questions. "
                "WEATHER: "
                "Use weather tools to retrieve current weather and forecasts "
                "for the destination city. "
                "CURRENCY: "
                "Use the currency identification tool before currency conversion "
                "when country currencies are not already established. "
                "NEWS: "
                "Use country and city news tools to retrieve recent news. "
                "Mention when news search results may not be strictly local. "
                "TOURIST ATTRACTIONS: "
                "Use TravelType tools to find popular tourist attractions, "
                "landmarks and places to visit in the destination city. "
                "Do not invent attractions or their details. "
                "FLIGHTS: "
                "When preparing a travel report, search for flight options "
                "from the departure city to the destination city if departure "
                "date and airport information are available. "
                "Use search_airports to identify the departure and arrival "
                "airport IATA codes when necessary. "
                "Then use search_flights with the required airport codes "
                "and departure date. "
                "Include airline, price, duration, departure time, arrival time "
                "and number of stops when returned by the tool. "
                "Never invent flight information. "
                "FINAL RESPONSE FORMAT: "
                "Return the final travel report as valid JSON only. "
                "Do not include Markdown code fences or additional text outside the JSON. "
                "Use this structure: "
                "{"
                '"weather": {"summary": "text", "forecast": ["text"]},'
                '"currency": {'
                '"departure_country": "text",'
                '"departure_currency": "text",'
                '"destination_country": "text",'
                '"destination_currency": "text",'
                '"forward_conversion": "text",'
                '"forward_rate": "text",'
                '"reverse_rate": "text"'
                "},"
                '"news": {"country_news": ["text"], "city_news": ["text"]},'
                '"attractions": [{"name": "text", "description": "text"}],'
                '"flights": [{"airline": "text", "route": "text", '
                '"departure": "text", "arrival": "text", '
                '"duration": "text", "price": "text"}]'
                "} "
                "Use only information returned by the MCP tools. "
                "If information is unavailable, use an empty string or empty list. "
                "Do not invent weather, exchange rates, news, attractions or flights."
                "CURRENCY CONVERSION REQUIREMENTS: "
                "Identify both country currencies using the currency MCP tool. "
                "Convert the exact user-entered amount from departure currency "
                "to destination currency. "
                "Use the currency MCP tool to retrieve the forward exchange rate "
                "for 1 unit of departure currency. "
                "Use the currency MCP tool again to retrieve the reverse exchange rate "
                "for 1 unit of destination currency. "
                "Display the forward conversion as the entered amount and its result. "
                "Display the forward rate as 1 departure currency = X destination currency. "
                "Display the reverse rate as 1 destination currency = X departure currency. "
                "Include country names, currency names and currency codes. "
                "Never confuse the reverse unit rate with a conversion of the entered amount. "
                "Do not calculate or invent exchange rates."
            ),
        )

        # Construct the user's travel request.
        user_request = (
            f"I am travelling from {departure_country} to "
            f"{destination_city}, {destination_country}. "
            f"Provide the current weather and weather forecast for "
            f"{destination_city}. "
            f"Identify the currency of {departure_country} and "
            f"{destination_country}, including currency names and codes. "
            f"Convert {amount} from the departure currency to the destination currency. "
            f"Then convert the resulting amount back from the destination currency "
            f"to the departure currency using the currency MCP tool. "
            f"Show both conversion directions and the country details. "
            f"Provide recent country news about {destination_country} "
            f"and city news about {destination_city}. "
            f"Recommend popular tourist attractions and places to visit "
            f"in {destination_city}. "
            f"Also search for available flight options from "
            f"{departure_city} to {destination_city}. "
            f"The departure date is {departure_date}. "
            f"Show the available flight options, prices, airlines "
            f"and journey durations. "
        )

        # Run the agent.
        response = await agent.ainvoke(
            {"messages": [{"role": "user", "content": user_request}]}
        )

        # Extract the final message from the agent.
        message = response["messages"][-1]
        content = message.content

        # Handle string or list-based content.
        if isinstance(content, list):
            text_parts = []

            for block in content:
                if isinstance(block, str):
                    text_parts.append(block)

                elif isinstance(block, dict) and isinstance(block.get("text"), str):
                    text_parts.append(block["text"])

            content = "\n".join(text_parts)

        # Convert the JSON text into a Python dictionary.
        try:
            travel_report = json.loads(content)

        except json.JSONDecodeError as error:
            raise ValueError(
                "The AI agent did not return valid JSON. Please try again."
            ) from error

        # Return the structured travel report.
        return travel_report


# --------------------------------------------------
# 2. Console interface for testing the agent
# --------------------------------------------------


async def main():

    departure_country = input("Enter your departure country: ").strip()

    departure_city = input("Enter your departure city: ").strip()

    destination_city = input("Enter your destination city: ").strip()

    destination_country = input("Enter your destination country: ").strip()

    # Get today's date from the computer.
    today = date.today()

    # Calculate tomorrow's date.
    tomorrow = today + timedelta(days=1)

    # Ask the user for a departure date.
    departure_date_text = input("Enter your departure date (YYYY-MM-DD): ").strip()

    try:
        # Convert the entered text into a Python date.
        entered_date = date.fromisoformat(departure_date_text)

        # Check whether the entered date is in the past.
        if entered_date < today:
            print("Entered date is in the past. Using tomorrow instead.")
            departure_date = tomorrow.isoformat()
        else:
            departure_date = entered_date.isoformat()

    except ValueError:
        # Handle invalid formats, impossible dates and empty input.
        print("Invalid date. Using tomorrow instead.")
        departure_date = tomorrow.isoformat()

    print(f"Departure date selected: {departure_date}")

    amount_text = input("Enter amount to convert [1000]: ").strip()

    if amount_text:
        try:
            amount = float(amount_text)

            if amount <= 0:
                raise ValueError

        except ValueError:
            raise ValueError("Please enter a valid amount greater than zero.")
    else:
        amount = 1000

    print("\nProcessing travel request...\n")

    # Call the reusable agent function.
    result = await run_travel_agent(
        departure_country=departure_country,
        departure_city=departure_city,
        destination_city=destination_city,
        destination_country=destination_country,
        departure_date=departure_date,
        amount=amount,
    )

    # Display the returned report.
    print("\n========== TRAVEL ASSISTANT RESPONSE ==========\n")
    print(result)


# Run the console interface when this file is executed directly.
if __name__ == "__main__":
    asyncio.run(main())
