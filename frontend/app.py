
import asyncio
import sys
from pathlib import Path
from datetime import date, timedelta

import streamlit as st

# Locate the project root directory
project_root = Path(__file__).resolve().parent.parent

# Allow Python to locate the agent module
sys.path.insert(0, str(project_root))

# Import the existing travel agent
from agent.travel_agent import run_travel_agent


# --------------------------------------------------
# 1. Configure the Streamlit page
# --------------------------------------------------

st.set_page_config(
    page_title="AI Travel Assistant",
    page_icon="✈️",
    layout="wide"
)

# Compact dashboard styling
st.markdown(
    """
    <style>
        /* Overall application font */
        .stApp {
            font-size: 13px;
        }

        /* Main content width and spacing */
        .block-container {
            max-width: 1050px;
            padding: 0.8rem 1.5rem 0.5rem;
        }

        /* Headings */
        h1 {
            font-size: 1.45rem !important;
        }

        h2 {
            font-size: 1.12rem !important;
        }

        h3 {
            font-size: 0.95rem !important;
        }

        /* Normal text */
        p,
        li,
        label,
        [data-testid="stCaptionContainer"] {
            font-size: 0.80rem !important;
        }

        /* Input fields and buttons */
        input,
        textarea,
        button {
            font-size: 0.82rem !important;
        }

        /* Smaller metric values */
        [data-testid="stMetricValue"] {
            font-size: 1.05rem !important;
        }

        [data-testid="stMetricLabel"] {
            font-size: 0.78rem !important;
        }

        /* Reduce vertical spacing */
        [data-testid="stVerticalBlock"] {
            gap: 0.45rem;
        }

        /* Compact bordered containers */
        [data-testid="stVerticalBlockBorderWrapper"] {
            padding: 0.65rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("✈️ AI Travel Assistant")

st.write(
    "Plan your journey with AI-powered weather, currency, "
    "news, tourist attractions and flight information."
)

st.divider()


# --------------------------------------------------
# 2. Travel input form
# --------------------------------------------------

st.subheader("🌍 Your Travel Details")

with st.form("travel_form"):

    col1, col2 = st.columns(2)

    with col1:
        departure_country = st.text_input(
            "Departure Country",
            placeholder="e.g. India"
        )

        departure_city = st.text_input(
            "Departure City",
            placeholder="e.g. Delhi"
        )

    with col2:
        destination_country = st.text_input(
            "Destination Country",
            placeholder="e.g. Norway"
        )

        destination_city = st.text_input(
            "Destination City",
            placeholder="e.g. Oslo"
        )

    st.subheader("📅 Travel Date")

    tomorrow = date.today() + timedelta(days=1)

    departure_date = st.date_input(
        "Departure Date",
        value=tomorrow,
        min_value=tomorrow
    )

    st.subheader("💰 Currency Details")

    amount = st.number_input(
        "Amount to Convert",
        min_value=0.0,
        value=1000.0,
        step=100.0
    )

    submitted = st.form_submit_button(
        "✈️ Plan My Trip",
        use_container_width=True
    )


# --------------------------------------------------
# 3. Process the submitted travel request
# --------------------------------------------------

if submitted:

    if not all([
        departure_country.strip(),
        departure_city.strip(),
        destination_city.strip(),
        destination_country.strip()
    ]):
        st.error("Please fill in all travel details.")

    else:

        if amount == 0:
            amount = 1000.0

        departure_date_text = departure_date.isoformat()

        try:

            with st.spinner(
                "Gathering weather, currency, news, attractions and flights..."
            ):

                travel_report = asyncio.run(
                    run_travel_agent(
                        departure_country=departure_country.strip(),
                        departure_city=departure_city.strip(),
                        destination_city=destination_city.strip(),
                        destination_country=destination_country.strip(),
                        departure_date=departure_date_text,
                        amount=amount
                    )
                )

            # --------------------------------------------------
            # 4. Display the travel report heading
            # --------------------------------------------------

            st.success("Your travel report is ready!")

            st.divider()

            st.header(
                f"🧳 {destination_city}, {destination_country}"
            )

            st.caption(
                f"{departure_city}, {departure_country} → "
                f"{destination_city}, {destination_country} "
                f"| Departure: {departure_date_text}"
            )

            # --------------------------------------------------
            # 5. Weather section
            # --------------------------------------------------

            st.divider()
            st.header("🌤️ Weather Information")

            weather = travel_report.get("weather", {})

            st.info(
                weather.get(
                    "summary",
                    "Weather information is unavailable."
                )
            )

            forecast = weather.get("forecast", [])

            if forecast:

                st.subheader("5-Day Weather Forecast")

                forecast_columns = st.columns(
                    min(len(forecast), 5)
                )

                for index, forecast_item in enumerate(forecast):

                    with forecast_columns[index % len(forecast_columns)]:

                        st.container(border=True).write(
                            forecast_item
                        )

            # --------------------------------------------------
            # 6. Currency section
            # --------------------------------------------------

            st.divider()
            st.header("💱 Currency Converter")

            currency = travel_report.get("currency", {})

            col1, col2 = st.columns(2)

            with col1:
                st.caption("DEPARTURE COUNTRY")
                st.write(
                    f"**{currency.get('departure_country', 'Unavailable')}**"
                )
                st.write(
                    currency.get("departure_currency", "Unavailable")
                )

            with col2:
                st.caption("DESTINATION COUNTRY")
                st.write(
                    f"**{currency.get('destination_country', 'Unavailable')}**"
                )
                st.write(
                    currency.get("destination_currency", "Unavailable")
                )

            st.divider()

            col1, col2 = st.columns(2)

            with col1:
                st.caption("FORWARD CONVERSION")
                st.markdown(
                    f"**{currency.get('forward_conversion', 'Unavailable')}**"
                )
                st.caption(
                    f"Rate: {currency.get('forward_rate', 'Unavailable')}"
                )

            with col2:
                st.caption("REVERSE EXCHANGE RATE")
                st.markdown(
                    f"**{currency.get('reverse_rate', 'Unavailable')}**"
                )

            # --------------------------------------------------
            # 7. News section
            # --------------------------------------------------

            st.divider()
            st.header("📰 Latest News")

            news = travel_report.get("news", {})

            news_col1, news_col2 = st.columns(2)

            with news_col1:

                st.subheader(
                    f"{destination_country} News"
                )

                for headline in news.get("country_news", []):

                    st.markdown(f"- {headline}")

            with news_col2:

                st.subheader(
                    f"{destination_city} News"
                )

                for headline in news.get("city_news", []):

                    st.markdown(f"- {headline}")

            # --------------------------------------------------
            # 8. Tourist attractions section
            # --------------------------------------------------

            st.divider()
            st.header("📍 Tourist Attractions")

            attractions = travel_report.get("attractions", [])

            if attractions:

                for attraction in attractions:

                    with st.container(border=True):

                        st.subheader(
                            attraction.get("name", "Attraction")
                        )

                        st.write(
                            attraction.get(
                                "description",
                                "No description available."
                            )
                        )

            else:

                st.info("No attractions were found.")

            # --------------------------------------------------
            # 9. Flight options section
            # --------------------------------------------------

            st.divider()
            st.header("✈️ Available Flight Options")

            flights = travel_report.get("flights", [])

            if flights:

                for index, flight in enumerate(flights, start=1):

                    with st.container(border=True):

                        st.subheader(
                            f"Option {index}: "
                            f"{flight.get('airline', 'Airline unavailable')}"
                        )

                        flight_col1, flight_col2 = st.columns(2)

                        with flight_col1:

                            st.write(
                                f"**Route:** {flight.get('route', 'Unavailable')}"
                            )

                            st.write(
                                f"**Departure:** {flight.get('departure', 'Unavailable')}"
                            )

                            st.write(
                                f"**Arrival:** {flight.get('arrival', 'Unavailable')}"
                            )

                        with flight_col2:

                            st.write(
                                f"**Duration:** {flight.get('duration', 'Unavailable')}"
                            )

                            st.metric(
                                "Price",
                                flight.get('price', 'Unavailable')
                            )

            else:

                st.info("No flight options were found.")

            st.divider()

            st.success(
                "Thank you for using AI Travel Assistant!"
            )

        except Exception as error:

            st.error(
                "Something went wrong while preparing your travel report."
            )

            st.exception(error)
