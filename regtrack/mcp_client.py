"""Client MCP stdio pour les outils utilisés par LangGraph."""
import asyncio
import json
import sys
from pathlib import Path

async def call_tool(name: str, arguments: dict) -> dict:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=sys.executable, args=['-m', 'regtrack.mcp_server'], cwd=str(Path(__file__).resolve().parents[1]))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            if result.isError:
                raise RuntimeError('Échec de l’outil MCP')
            if result.structuredContent is not None:
                return result.structuredContent
            return json.loads(result.content[0].text)

def compare_via_mcp(**arguments):
    return asyncio.run(call_tool('compare_article_versions', arguments))
