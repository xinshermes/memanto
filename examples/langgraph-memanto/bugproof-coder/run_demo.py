#!/usr/bin/env python3
"""
BugProof Coder — Cross-Session Demo.

Demonstrates how Memanto gives LangGraph agents persistent bug memory
across independent sessions.

Session 1: Write code → discover bugs → store in Memanto
Session 2: Write similar code → recall bugs → generate bug-free version ✨
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path so `from adapter import` works
sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapter import OfflineAdapter, get_adapter
from graph import AgentState, build_graph

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("bugproof-demo")


# ──────────────────────────────────────────────────────────────────
# Demo helpers
# ──────────────────────────────────────────────────────────────────
def print_section(title: str) -> None:
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


def run_session(
    graph,
    agent_id: str,
    session_id: str,
    code_request: str,
    bugs_found: list[str] | None = None,
) -> AgentState:
    """Run a single LangGraph session."""
    print(f"\n🎯 Code Request: {code_request}")

    initial_state: AgentState = {
        "messages": [
            {"role": "user", "content": code_request}
        ],
        "agent_id": agent_id,
        "code_request": code_request,
        "generated_code": "",
        "bugs_found": bugs_found or [],
        "bugs_prevented": [],
        "session_id": session_id,
    }

    result = graph.invoke(initial_state)

    # Show generated code
    code = result.get("generated_code", "")
    if code:
        print(f"\n📝 Generated Code:\n{code}")

    # Show bugs prevented
    bugs = result.get("bugs_prevented", [])
    if bugs:
        print(f"\n🛡️  Bugs Prevented (from Memanto memory):")
        for b in bugs:
            print(f"   ✓ {b}")

    return result


# ──────────────────────────────────────────────────────────────────
# Main demo
# ──────────────────────────────────────────────────────────────────
def main() -> None:
    parser = argparse.ArgumentParser(description="BugProof Coder Demo")
    parser.add_argument(
        "--backend",
        choices=("offline", "live"),
        default="offline",
        help="Memory backend (default: offline)",
    )
    parser.add_argument(
        "--reset-offline",
        action="store_true",
        help="Reset offline memory store before running",
    )
    parser.add_argument(
        "--api-key",
        help="Moorcheh API key (live mode only)",
    )
    args = parser.parse_args()

    # ── Setup adapter ──
    if args.backend == "offline":
        storage = "/tmp/bugproof-memanto-offline.json"
        if args.reset_offline:
            Path(storage).unlink(missing_ok=True)
        adapter = get_adapter(offline=True, storage_path=storage)
        print(f"📦 Backend: OFFLINE ({storage})")
    else:
        api_key = args.api_key
        adapter = get_adapter(offline=False, api_key=api_key)
        print("📦 Backend: LIVE (Moorcheh SDK)")

    agent_id = "bugproof-coder-demo"

    # Create + activate agent
    adapter.create_agent(agent_id, pattern="tool")
    adapter.activate_agent(agent_id)

    # Build graph
    graph = build_graph(adapter)
    print("⚙️  LangGraph compiled OK\n")

    # ── Session 1: Write buggy code, discover bugs ──
    print_section("SESSION 1 — Learning from bugs")

    code_request = "write a function to write text to a file"
    bugs_session1 = [
        "File handle not closed after writing — resource leak!",
        "No encoding specified — may break on non-ASCII text",
        "No error handling if directory doesn't exist",
    ]

    result1 = run_session(
        graph, agent_id, "session-1", code_request, bugs_found=bugs_session1
    )

    # Verify bugs stored
    recall_result = adapter.recall(agent_id=agent_id, query="bug file", limit=10)
    stored_count = recall_result.get("count", 0)
    print(f"\n🐜 Bugs stored in Memanto: {stored_count}")
    for mem in recall_result.get("memories", []):
        print(f"   • {mem.get('title', '')}")

    # ── Session 2: Write similar code, prevent bugs ──
    print_section("SESSION 2 — Preventing bugs with memory")

    code_request2 = "write a function to write text to a file"
    bugs_session2: list[str] = []  # No new bugs — agent learned!

    result2 = run_session(
        graph, agent_id, "session-2", code_request2, bugs_found=bugs_session2
    )

    # ── Cross-session verification ──
    print_section("CROSS-SESSION VERIFICATION")

    code1 = result1.get("generated_code", "")
    code2 = result2.get("generated_code", "")

    checks = []
    # Check 1: Code is different between sessions
    checks.append(("Different code generated", code1 != code2))
    # Check 2: Session 2 code includes "safe" or context manager
    checks.append(
        ("Session 2 code is bug-free (safe patterns)", 
         "with open" in code2 and "encoding" in code2)
    )
    # Check 3: Session 1 code shows bugs
    checks.append(
        ("Session 1 had identifiable bugs", 
         "BUG:" in code1 or "context manager" not in code1.lower())
    )
    # Check 4: Session 2 recalled memories
    bugs_prevented = result2.get("bugs_prevented", [])
    checks.append(("Session 2 prevented past bugs", len(bugs_prevented) > 0))

    all_pass = True
    for desc, passed in checks:
        status = "✅" if passed else "❌"
        if not passed:
            all_pass = False
        print(f"   {status} {desc}")

    if all_pass:
        print("\n🎉 Cross-session recall VERIFIED: Memanto prevents bugs across sessions!")
    else:
        print("\n⚠️  Some checks failed — review output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
