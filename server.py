#!/usr/bin/env python3
"""
Perenual MCP Server — Streamable HTTP transport.
Exposes Perenual plant care API (perenual.com) as MCP tools.

API key is read from PERENUAL_API_KEY environment variable,
which Hermes injects via config.yaml env: block.
"""

import os
import sys
import json
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

# ── Configuration ──────────────────────────────────────────────
API_KEY = os.environ.get("PERENUAL_API_KEY", "")
BASE_URL = "https://perenual.com/api"

mcp = FastMCP(
    "perenual",
    instructions="Perenual plant care API — 10,000+ curated species with watering, sunlight, soil, hardiness, pest, and care guide data.",
)


# ── Helpers ────────────────────────────────────────────────────

async def _api(method: str, endpoint: str, params: dict | None = None) -> dict[str, Any]:
    """Call Perenual API with error handling."""
    if not API_KEY:
        return {"error": "PERENUAL_API_KEY not configured. Set in profile .env and config.yaml env: block."}

    url = f"{BASE_URL}/{endpoint.lstrip('/')}"
    params = params or {}
    params["key"] = API_KEY

    async with httpx.AsyncClient(timeout=30) as client:
        if method.upper() == "GET":
            resp = await client.get(url, params=params)
        else:
            return {"error": f"Unsupported method: {method}"}

        if resp.status_code == 429:
            return {"error": "Rate limit exceeded. Wait 60 seconds before retrying.", "retry_after": 60}
        if resp.status_code == 401:
            return {"error": "Invalid or expired API key. Verify PERENUAL_API_KEY."}
        if resp.status_code != 200:
            return {"error": f"Perenual API returned {resp.status_code}", "body": resp.text[:500]}

        try:
            return resp.json()
        except json.JSONDecodeError:
            return {"error": "Invalid JSON response from Perenual API.", "body": resp.text[:500]}


# ── Tools ──────────────────────────────────────────────────────

@mcp.tool()
async def search_species(query: str, page: int = 1) -> dict[str, Any]:
    """Search for plants by name (common or scientific). Returns species list with basic care data: watering, sunlight, soil, hardiness zone, and a brief description. Use this as the primary lookup — it returns IDs you can pass to get_species_detail for full care guides.

    Args:
        query: Plant name to search for (e.g. 'lavender', 'Rosa', 'tomato')
        page: Page number for paginated results (default 1)
    """
    return await _api("GET", "/species-list", {"q": query, "page": page})


@mcp.tool()
async def get_species_detail(species_id: int) -> dict[str, Any]:
    """Get the full care guide for a specific species by its ID. Returns detailed data: watering frequency, sunlight requirements, soil type and pH, hardiness zone range, growth stages, propagation methods, pruning schedule, pest susceptibility, and companion planting suggestions.

    Args:
        species_id: The numeric species ID (obtained from search_species results)
    """
    return await _api("GET", f"/species/details/{species_id}")


@mcp.tool()
async def find_by_attribute(
    tag: str | None = None,
    sunlight: str | None = None,
    watering: str | None = None,
    hardiness_zone: str | None = None,
    soil_type: str | None = None,
    plant_type: str | None = None,
) -> dict[str, Any]:
    """Search for plants filtered by care attributes. Maps derp-yardly's plant attribute tag system to Perenual's search parameters. Use for queries like 'shade-tolerant drought-resistant perennials for zone 6'.

    Args:
        tag: A general search keyword / attribute tag from the plant attribute system
        sunlight: Sunlight filter — 'full_sun', 'part_shade', or 'full_shade'
        watering: Watering filter — 'minimum', 'average', or 'frequent'
        hardiness_zone: USDA zone (e.g. '6b', '9a')
        soil_type: Soil preference — 'sandy', 'loamy', 'clay', 'acidic', 'alkaline', 'neutral'
        plant_type: Plant habit — 'tree', 'shrub', 'vine', 'herbaceous', 'succulent', 'fern', 'grass'
    """
    params: dict[str, Any] = {}
    if tag:
        params["q"] = tag
    if sunlight:
        params["sunlight"] = sunlight
    if watering:
        params["watering"] = watering
    if hardiness_zone:
        params["hardiness_zone"] = hardiness_zone
    if soil_type:
        params["soil_type"] = soil_type
    if plant_type:
        params["plant_type"] = plant_type
    return await _api("GET", "/species-list", params)


# ── Resources ──────────────────────────────────────────────────

@mcp.resource("hardiness://zones")
def hardiness_zones() -> str:
    """Return USDA hardiness zone reference data."""
    return json.dumps(
        {
            "usda_zones": {
                "3a": "-40 to -35 °F",
                "3b": "-35 to -30 °F",
                "4a": "-30 to -25 °F",
                "4b": "-25 to -20 °F",
                "5a": "-20 to -15 °F",
                "5b": "-15 to -10 °F",
                "6a": "-10 to -5 °F",
                "6b": "-5 to 0 °F",
                "7a": "0 to 5 °F",
                "7b": "5 to 10 °F",
                "8a": "10 to 15 °F",
                "8b": "15 to 20 °F",
                "9a": "20 to 25 °F",
                "9b": "25 to 30 °F",
                "10a": "30 to 35 °F",
                "10b": "35 to 40 °F",
                "11a": "40 to 45 °F",
                "11b": "45 to 50 °F",
                "12a": "50 to 55 °F",
                "12b": "55 to 60 °F",
                "13a": "60 to 65 °F",
                "13b": "65 to 70 °F",
            }
        },
        indent=2,
    )


# ── Main ───────────────────────────────────────────────────────

def main() -> None:
    """Run Perenual MCP server with Streamable HTTP transport.

    HTTP settings are controlled via FASTMCP_ environment variables:
      FASTMCP_HOST (default: 127.0.0.1)
      FASTMCP_PORT (default: 8652)
      FASTMCP_STATELESS_HTTP=true
      FASTMCP_JSON_RESPONSE=true
      FASTMCP_STREAMABLE_HTTP_PATH=/mcp
    Set these in config.yaml mcp_servers.perenual.env: block.
    """
    if not API_KEY:
        print("ERROR: PERENUAL_API_KEY environment variable not set.", file=sys.stderr)
        print("       Set it in the profile .env and in config.yaml mcp_servers.perenual.env:", file=sys.stderr)
        sys.exit(1)

    print(f"Perenual MCP server starting (streamable-http)...", file=sys.stderr)
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
