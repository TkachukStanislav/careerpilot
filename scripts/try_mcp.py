import asyncio
import sys

from mcp import Client, StdioServerParameters


async def main():
    server = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp_server"])
    async with Client(server) as client:
        tools = await client.list_tools()
        for tool in tools.tools:
            print("інструмент:", tool.name)

        result = await client.call_tool("find_vacancies", {"query": "Python бекенд", "limit": 2})
        print(result)


asyncio.run(main())