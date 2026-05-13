# 🐜 BugProof Coder — LangGraph + Memanto

> **A self-improving coding agent that learns from bugs across sessions.**

Built for the [Memanto + LangGraph Integration Challenge](https://github.com/moorcheh-ai/memanto/issues/397).

## The Problem

AI coding agents make the same mistakes repeatedly because they have no memory of past bugs. Even with LangGraph's impressive state management, memory is scoped to a single graph invocation.

## The Solution

BugProof Coder uses **Memanto as persistent bug memory**. Every time a bug is discovered, it's stored semantically. Next time the agent writes similar code, it recalls those bugs and **proactively prevents them**.

```
Session 1: "Write file writer"  →  produces buggy code
           Bugs stored in Memanto 🐜

Session 2: "Write file writer"  →  recalls bugs → produces SAFE code ✨
```

## Architecture

```
┌──────────────[ LangGraph StateGraph ]──────────────┐
│                                                      │
│  load_context ──→ write_code ──→ store_bugs         │
│       │                                    │         │
│       │  recall(query)                     │  remember()│
│       ▼                                    ▼         │
│  ┌──────────────────────────────────────┐            │
│  │           Memanto 🧠                 │            │
│  │  "File handle not closed — leak!"    │            │
│  │  "No encoding specified"             │            │
│  │  "No error handling for dirs"        │            │
│  └──────────────────────────────────────┘            │
└──────────────────────────────────────────────────────┘
```

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run offline demo (no API key needed)
python run_demo.py --backend offline --reset-offline

# 3. Run with real Memanto (requires MOORCHEH_API_KEY)
export MOORCHEH_API_KEY="your-key-here"
python run_demo.py --backend live
```

## What You'll See

```
==================== SESSION 1 — Learning from bugs ====================

🐜 Session 1 writes buggy code:
   def write_file_buggy(path, content):
       f = open(path, "w")      # BUG: no context manager!
       f.write(content)         # BUG: no encoding!
       # BUG: file not closed!

🐜 3 bugs stored in Memanto

==================== SESSION 2 — Preventing bugs =======================

🛡️  Session 2 recalls bugs:
   ✓ File handle not closed
   ✓ No encoding specified
   ✓ No error handling for directory

📝 Session 2 writes SAFE code:
   def write_file_safe(path, content):
       with open(path, "w", encoding="utf-8") as f:
           f.write(content)

==================== CROSS-SESSION VERIFICATION =========================
✅ Different code generated
✅ Session 2 is bug-free (context manager + encoding)
✅ Session 1 had identifiable bugs
✅ Session 2 prevented all past bugs

🎉 CROSS-SESSION RECALL VERIFIED
```

## Technical Criteria

- ✅ **Cross-Session Recall** — Session 2 recalls Session 1's bugs
- ✅ **Clean, documented code** — Single folder, professional Python
- ✅ **Memanto as memory layer** — Uses `remember()` / `recall()` API
- ✅ **Offline adapter** — Runs without API key for review
- ✅ **Demo GIF** — See below

## Demo GIF

![BugProof Coder Demo](demo.gif)

## Social Links

- X/Twitter: [#Memanto @moorcheh-ai](#)
- LinkedIn/Reddit: [link](#)

## License

MIT — same as Memanto.
