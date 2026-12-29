import asyncio
from pathlib import Path
from fastmcp import Client

# SERVER_FILE = "../mcp_servers/utillityServer.py"
#SERVER_FILE = "../mcp_servers/weatherServer.py"
SERVER_FILE = "../mcp_servers/knowledgebase/knowledgeBaseServer.py"
SAMPLE_INPUT = {"search_knowledge_base": {"query": "What is the company's leave policy?"}}

# SAMPLE_INPUT = {"get_city_weather": {"city": "Mansa"}}


def result_to_text(result):
    parts = []
    for item in result.content:
        if item.type == "text":
            parts.append(item.text)
    return "\n".join(parts).strip()

async def main():
    async with Client(Path(SERVER_FILE)) as client:
        # current_time = await client.call("get_current_time")
        # print(f"Current time from server: {current_time}")
        tools = await client.list_tools()
        for tool in tools:
            print("Tool Name:", tool.name)
            print("Description:", tool.description) 
            print("Input Schema:", tool.input_schema)

            result = await client.call_tool(tool.name, SAMPLE_INPUT.get(tool.name, {}))
            print("Result:", result_to_text(result))
            print("********")

asyncio.run(main())