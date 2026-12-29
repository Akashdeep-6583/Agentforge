
# olama => json => python object(chat completion)
from datetime import datetime
import requests
import os  # new: needed for os.getenv in get_user_city
import json
from Utilities.utilities import log
from rag import search  # new: needed for knowledge base search


def get_city_weather(city):
    # 1st try: wttr.in (your original approach)
    wttr_error = ""  # new: defined up front so it always exists for the final error message
    try:
        url = f"https://wttr.in/{requests.utils.quote(city)}?format=3"
        # old: response = requests.get(url, timeout=10)
        response = requests.get(url, timeout=10, headers={"User-Agent": "curl/8.0"})  # new: wttr.in can reject requests without a curl-like User-Agent
        response.raise_for_status()
        return response.text.strip()
    except requests.RequestException as e:
        wttr_error = str(e)

    # 2nd try (fallback): Open-Meteo, free and needs no API key
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1},
            timeout=10,
        )
        geo.raise_for_status()
        results = geo.json().get("results")
        if not results:
            return f"Could not find a city named '{city}'."
        place = results[0]

        weather = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current_weather": "true",
            },
            timeout=10,
        )
        weather.raise_for_status()
        current = weather.json()["current_weather"]
        return (
            f"{place['name']}: {current['temperature']}°C, "
            f"wind {current['windspeed']} km/h"
        )
    except (requests.RequestException, KeyError) as e:
        return f"Could not fetch weather. wttr.in error: {wttr_error} | Open-Meteo error: {e}"



# new: searches the company knowledge base using RAG
def search_knowledge_base(query):
    results = search(query, top_k=2)

    log(f"📚 Knowledge base search: {query}")
    for r in results:
        log(f"   {r['score']:.2f} - {r['source']} #{r['chunk_id']}")

    blocks = []
    for r in results:
        sourceFileName = r['source']
        chunkId = r['chunk_id']
        chunkText = r['text']

        header = f"[{sourceFileName} #{chunkId}]"
        block = f"{header}\n{chunkText}"
        blocks.append(block)

    return "\n\n".join(blocks)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_city_weather",
            "description": "returns the current weather for a given city. The city must be a real city name like 'Delhi'. If the user did not name a city, first call get_user_city, wait for its result, then call this tool with that result. Never pass a function name as the city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City to get the weather for.",
                    }
                },
                "required": ["city"],
            },
        },
    },
    
    # new: knowledge base search tool
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "Searches the Zorvex Technologies company knowledge base: leave, medical, HR, hiring, tech, incident reports and travel expense policies. Use it for any question about company policies or documents. Returns the most relevant passages with their source.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The user's question, rewritten as a short, self-contained search query.",
                    }
                },
                "required": ["query"],
            },
        },
    },
]


FUNCTION_NAME_TO_FUNCTION_MAP = {
    "get_city_weather": get_city_weather,
    "search_knowledge_base": search_knowledge_base,  # new: added knowledge base mapping
}


def run_tool(tool_call):
    func_name = tool_call.function.name
    func_args = {}
    try:
        func_args = json.loads(tool_call.function.arguments or "{}")
        log(f" {func_name} ({func_args})")
        fn = FUNCTION_NAME_TO_FUNCTION_MAP[func_name]
        result = fn(**func_args)
    except Exception as e:
        result = f"Error while running {func_name} : {e}"

    log(f"   {result}")
    return str(result)
