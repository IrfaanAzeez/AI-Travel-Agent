
import asyncio
import sys
from pathlib import Path

from langchain.mcp import MCPAdapter


async def main():

    # Locate the project directory
    project_root = Path(__file__).resolve().parent.parent

    # Configure all three MCP servers
    config = {
        "mcpServers": {
            "weather": {
                "command": sys.executable,
                "args": [
                    str(project_root / "mcp-servers" / "weather-mcp" / "server.py")
                ]
            },
            "currency": {
                "command": sys.executable,
                "args": [
                    str(project_root / "mcp-servers" / "currency-mcp" / "server.py")
                ]
            },
            "news": {
                "command": sys.executable,
                "args": [
                    str(project_root / "mcp-servers" / "news-mcp" / "server.py")
                ]
            }
        }
    }

    # Connect to all three MCP servers
    async with MCPAdapter(config) as adapter:

        # Discover all available tools
        tools = await adapter.list_tools()

        # Helper function to execute an MCP tool
        async def execute_tool(tool_name, arguments):

            tool = next(
                tool for tool in tools
                if tool.name == tool_name
            )

            print(f"\nExecuting: {tool_name}", flush=True)

            result = await tool.ainvoke(arguments)

            print("Result:", result, flush=True)

            return result

        print("\n========== WEATHER TESTS ==========")

        # 1. Current weather
        await execute_tool(
            "weather_get_current_weather",
            {
                "city": "Oslo",
                "country": "Norway"
            }
        )

        # 2. Weather forecast
        await execute_tool(
            "weather_get_weather_forecast",
            {
                "city": "Oslo",
                "country": "Norway"
            }
        )

        print("\n========== CURRENCY TESTS ==========")

        # 3. Identify currencies
        await execute_tool(
            "currency_get_currency_code",
            {
                "departure_country": "India",
                "destination_country": "Norway"
            }
        )

        # 4. Convert INR to NOK
        await execute_tool(
            "currency_convert_currency",
            {
                "departure_currency": "INR",
                "destination_currency": "NOK",
                "amount": 1000
            }
        )

        print("\n========== NEWS TESTS ==========")

        # 5. Country news
        await execute_tool(
            "news_get_country_news",
            {
                "country": "Norway"
            }
        )

        # 6. City news
        await execute_tool(
            "news_get_city_news",
            {
                "city": "Oslo",
                "country": "Norway"
            }
        )

        print("\n========== ALL TESTS COMPLETED ==========")


if __name__ == "__main__":
    asyncio.run(main())
