"""
BugProof Coder — LangGraph + Memanto workflow.

A self-improving coding agent that stores discovered bugs in Memanto
and proactively prevents them in future sessions.

Architecture:
  ┌──────────────[ Session 1 ]──────────────┐
  │  load_context → write_code → store_bugs  │
  └─────────────────────────────────────────┘
           │  bugs stored in Memanto
           ▼
  ┌──────────────[ Session 2 ]──────────────┐
  │  load_context → write_code → verify      │
  │  (recalls old bugs, avoids them)         │
  └─────────────────────────────────────────┘
"""

from __future__ import annotations

import logging
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    """LangGraph agent state.

    ``messages`` accumulates the conversation via LangGraph's
    ``add_messages`` reducer.
    """
    messages: Annotated[list[Any], add_messages]
    agent_id: str
    code_request: str
    generated_code: str
    bugs_found: list[str]
    bugs_prevented: list[str]
    session_id: str


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------

def load_context_node(state: AgentState, adapter: Any) -> dict[str, Any]:
    """Load relevant bug memories from Memanto before coding."""
    agent_id = state["agent_id"]
    request = state.get("code_request", "")

    result = adapter.recall(agent_id=agent_id, query=f"bug code {request}", limit=10)
    memories = result.get("memories", [])

    if memories:
        bug_list = "\n".join(
            f"  • [{m.get('type', 'bug')}] {m.get('title', '')}: {m.get('content', '')}"
            for m in memories
        )
        context_msg = f"⚠️  Past bugs recalled from Memanto:\n{bug_list}\n\nAvoid these patterns!"
        bugs_prevented = [
            m.get("title", "unknown bug") for m in memories
        ]
    else:
        context_msg = "📝 No past bug memories — this is a fresh start."
        bugs_prevented = []

    return {
        "messages": [{"role": "system", "content": context_msg}],
        "bugs_prevented": bugs_prevented,
    }


def write_code_node(state: AgentState) -> dict[str, Any]:
    """Generate code, incorporating bug-prevention context from memory."""
    request = state.get("code_request", "")
    bugs_prevented = state.get("bugs_prevented", [])

    # Build a careful prompt that references known bugs
    if bugs_prevented:
        prevention = (
            "CRITICAL: You have been warned about these bugs from past sessions:\n"
            + "\n".join(f"  - {b}" for b in bugs_prevented)
            + "\n\nDo NOT repeat them. Write clean, bug-free code."
        )
    else:
        prevention = ""

    code = _generate(request, prevention)
    return {
        "generated_code": code,
        "messages": [
            {"role": "assistant", "content": f"```python\n{code}\n```"}
        ],
    }


def store_bugs_node(state: AgentState, adapter: Any) -> dict[str, Any]:
    """Store discovered bugs in Memanto for future recall."""
    bugs = state.get("bugs_found", [])
    stored: list[str] = []

    for bug in bugs:
        try:
            adapter.remember(
                agent_id=state["agent_id"],
                memory_type="event",
                title=f"Bug: {bug[:80]}",
                content=bug,
                tags=["bug", "code", "lesson"],
                confidence=0.95,
                provenance="explicit_statement",
            )
            stored.append(bug)
        except Exception:
            logger.exception("Failed to store bug in Memanto")

    return {
        "messages": [
            {
                "role": "system",
                "content": f"🐜 Stored {len(stored)} bug(s) in Memanto for future prevention.",
            }
        ],
    }


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def build_graph(adapter: Any) -> StateGraph:
    """Build the BugProof Coder LangGraph StateGraph."""
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("load_context", lambda s: load_context_node(s, adapter))
    workflow.add_node("write_code", write_code_node)
    workflow.add_node("store_bugs", lambda s: store_bugs_node(s, adapter))

    # Edges
    workflow.set_entry_point("load_context")
    workflow.add_edge("load_context", "write_code")
    workflow.add_edge("write_code", "store_bugs")
    workflow.add_edge("store_bugs", END)

    return workflow.compile()


# ---------------------------------------------------------------------------
# Code generation (demo purpose — uses templates, not real LLM)
# ---------------------------------------------------------------------------

def _generate(request: str, prevention_hint: str = "") -> str:
    """Generate code for the given request.

    In a real application this would call an LLM.
    For the demo, we return realistic code that can be compared
    between sessions to show the effect of bug memory.
    """
    request_lower = request.lower()

    if "file" in request_lower and "write" in request_lower:
        if prevention_hint:
            return (
                '# SAFE: File writer with context manager + encoding\n'
                "from pathlib import Path\n\n\n"
                "def write_file_safe(path: str, content: str) -> None:\n"
                '    """Write content to a file safely, closing handle properly."""\n'
                "    file_path = Path(path)\n"
                "    file_path.parent.mkdir(parents=True, exist_ok=True)\n"
                '    with open(file_path, "w", encoding="utf-8") as f:\n'
                "        f.write(content)\n"
            )
        return (
            '# BUGGY: File writer without context manager\n'
            "def write_file_buggy(path: str, content: str) -> None:\n"
            '    f = open(path, "w")\n'
            "    f.write(content)\n"
            "    # BUG: file handle not closed!\n"
        )

    if "parse" in request_lower and "json" in request_lower:
        if prevention_hint:
            return (
                '# SAFE: JSON parser with error handling\n'
                "import json\n\n\n"
                "def parse_json_safe(raw: str) -> dict | None:\n"
                '    """Parse JSON with proper error handling."""\n'
                "    try:\n"
                "        return json.loads(raw)\n"
                "    except (json.JSONDecodeError, TypeError) as e:\n"
                '        print(f"Parse error: {e}")\n'
                "        return None\n"
            )
        return (
            '# BUGGY: JSON parser without error handling\n'
            "import json\n\n\n"
            "def parse_json_buggy(raw: str) -> dict:\n"
            '    return json.loads(raw)  # BUG: crashes on invalid JSON!\n'
        )

    # Default
    return (
        "# Generated code for: " + request + "\n"
        "def process() -> None:\n"
        '    print("Hello from BugProof Coder!")\n'
    )
