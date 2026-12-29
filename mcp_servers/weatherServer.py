import requests
from fastmcp import FastMCP

mcp = FastMCP("Weather Server")

@mcp.tool() #decorator to register the function as a tool in the FastMCP server
# Without this decorator, get_city_weather() would simply be an ordinary Python function 
# and would not be registered as an MCP tool.
def get_city_weather(city):
    """Returns the current weather for a given city."""
    url = f"https://wttr.in/{city}?format=3"
    response = requests.get(url, timeout=10)
    response.raise_for_status() #This will raise HTTPError if something goes wrong
    return response.text

mcp.run(show_banner=False)