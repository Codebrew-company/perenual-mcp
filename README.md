# Perenual MCP Server

Python MCP server wrapping the [Perenual.com](https://perenual.com) plant care API — 10,000+ curated species.

## Setup

```bash
uv sync
```

## Run

```bash
PERENUAL_API_KEY=your-key-here uv run python server.py
```

The server runs in Streamable HTTP mode. `FASTMCP_` env vars control host/port/stateless mode.

## MCP Tools

| Tool | Description |
|---|---|
| `search_species` | Search plants by name (common or scientific) |
| `get_species_detail` | Full care guide by species ID |
| `find_by_attribute` | Filter by care attributes (sunlight, watering, zone, soil, type) |

## Resource

| URI | Content |
|---|---|
| `hardiness://zones` | USDA zone reference data |
