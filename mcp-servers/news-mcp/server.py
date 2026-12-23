import os
import requests
import pycountry

from dotenv import load_dotenv
from mcp.server import MCPServer


load_dotenv()
API_KEY = os.getenv("NEWS_API_KEY")
mcp = MCPServer("News MCP Server")

@mcp.tool("get_country_news")
def get_country_news(country : str) -> str:
    """Retrieve top news headlines for a given country."""

    if not API_KEY:
        return "Error: News API key not found"

    try:
        country_info = pycountry.countries.lookup(country)

        url = "https://newsapi.org/v2/everything"

        params = {
            "q": country,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 5,
        }

        headers = {
            "X-Api-Key": API_KEY
        }

        response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()

        data = response.json()

        if data.get("status") != "ok":
            return f"NewsAPI error: {data.get('message', 'Unknown error')}"

        articles = data.get("articles", [])

        if not articles:
            return f"No headlines found for {country}."

        results = []

        for article in articles:
            results.append(
                f"Title: {article.get('title')}\n"
                f"Source: {article.get('source', {}).get('name')}\n"
                f"Description: {article.get('description')}\n"
                f"Published: {article.get('publishedAt')}\n"
                f"URL: {article.get('url')}"
            )

        return (
            f"Top 5 News Artcicles for {country}:\n\n"
            + "\n\n".join(results)
        )
    
    except LookupError:
        return f"Error: Country not recognized: {country}"

    except requests.exceptions.RequestException as e:
        return f"Network error while retrieving news: {e}"
        

@mcp.tool("get_city_news")
def get_city_news(city: str, country: str) -> str:
    """Retrieve news articles related to a specific city and country."""

    if not API_KEY:
        return "Error: News API key not found."

    try:
        pycountry.countries.lookup(country)

        url = "https://newsapi.org/v2/everything"

        params = {
            "q": f'"{city}" AND "{country}"',
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 5
        }

        headers = {
            "X-Api-Key": API_KEY
        }

        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=15
        )
        response.raise_for_status()

        data = response.json()

        if data.get("status") != "ok":
            return f"NewsAPI error: {data.get('message', 'Unknown error')}"

        articles = data.get("articles", [])

        if not articles:
            return f"No articles found for {city}, {country}."

        results = []

        for article in articles:
            results.append(
                f"Title: {article.get('title')}\n"
                f"Source: {article.get('source', {}).get('name')}\n"
                f"Description: {article.get('description')}\n"
                f"Published: {article.get('publishedAt')}\n"
                f"URL: {article.get('url')}"
            )

        return (
            f"Top 5 News Articles for {city}, {country}:\n\n"
            + "\n\n".join(results)
        )

    except LookupError:
        return f"Error: Country not recognized: {country}"

    except requests.exceptions.RequestException as e:
        return f"Network error while retrieving news: {e}"
    
if __name__ == "__main__":
    mcp.run(transport="stdio")