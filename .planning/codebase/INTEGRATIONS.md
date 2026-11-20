# Integrations

This document details the external APIs and third-party integrations used by the AgriGuard project.

## Real Data APIs (Public, Zero-key Required)
*   **Open-Meteo API:** Used for weather and environmental data.
    *   Forecast URL: `https://api.open-meteo.com/v1/forecast`
    *   Archive URL: `https://archive-api.open-meteo.com/v1/archive`
    *   Flood URL: `https://flood-api.open-meteo.com/v1/flood`
*   **SoilGrids REST API:** Used for soil property queries.
    *   URL: `https://rest.isric.org/soilgrids/v2.0/properties/query`
*   **Earth Search STAC API:** Used for satellite/earth observation data (hosted by AWS Element 84).
    *   URL: `https://earth-search.aws.element84.com/v1/search`

## Optional Enterprise / Extended Integrations
*   **Microsoft Planetary Computer:** Extended satellite imagery. (Configured via `PLANETARY_COMPUTER_API_KEY`).
*   **Copernicus / Sentinel Hub:** Advanced satellite data platform. (Configured via `SENTINEL_HUB_CLIENT_ID` and `SENTINEL_HUB_CLIENT_SECRET`).
