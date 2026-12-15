"""Vérifie que le serveur MCP démarre et expose ses outils."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "regtrack.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Outils exposés :", [t.name for t in tools.tools])

            res = await session.call_tool("list_corpus", {})
            print("\nlist_corpus :", res.content[0].text[:300])

            res = await session.call_tool(
                "search_articles",
                {"query": "délai de notification d'une violation de données", "law": "RGPD", "k": 3},
            )
            print("\nsearch_articles :", res.content[0].text[:400])


asyncio.run(main())