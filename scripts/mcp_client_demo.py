
"""Validation des outils MCP de RegTrack."""

import asyncio
import os
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 180


async def test_tool(session, name, arguments):
    print(f"\n[TEST] {name}", flush=True)
    start = time.perf_counter()

    try:
        result = await asyncio.wait_for(
            session.call_tool(name, arguments),
            timeout=TIMEOUT,
        )

        duration = time.perf_counter() - start

        if result.isError:
            print(f"[ERREUR] {result.content}", flush=True)
            return False

        print(f"[OK] {name} : {duration:.2f} s", flush=True)

        for content in result.content[:2]:
            print(getattr(content, "text", str(content))[:600])

        return True

    except TimeoutError:
        print(f"[TIMEOUT] {name} : {TIMEOUT} s", flush=True)
        return False

    except Exception as exc:
        print(f"[ERREUR] {name} : {exc}", flush=True)
        return False


async def main():
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["HF_HUB_OFFLINE"] = "1"
    env["TOKENIZERS_PARALLELISM"] = "false"

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "regtrack.mcp_server"],
        cwd=str(ROOT),
        env=env,
    )

    checks = [
        ("list_corpus", {}),
        ("get_article", {
            "law": "RGPD",
            "version": "2016",
            "article": "33",
        }),
        ("search_articles", {
            "query": "Délai de notification d'une violation de données",
            "law": "RGPD",
            "k": 3,
        }),
        ("compare_article_versions", {
            "law": "AI Act",
            "article": "5",
            "v_old": "2021-proposition",
            "v_new": "2024",
        }),
    ]

    results = []

    print("Démarrage du serveur MCP...", flush=True)

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await asyncio.wait_for(
                session.initialize(), timeout=60
            )

            tools = await asyncio.wait_for(
                session.list_tools(), timeout=30
            )

            print("Outils exposés :")
            for tool in tools.tools:
                print(f" - {tool.name}")

            for name, arguments in checks:
                success = await test_tool(
                    session, name, arguments
                )
                results.append(success)

    print("\n" + "=" * 50)
    print("BILAN DE VALIDATION MCP")
    print(f"Tests réussis : {sum(results)}/{len(checks)}")
    print("=" * 50)

    return all(results)


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nValidation interrompue.")
        sys.exit(130)
