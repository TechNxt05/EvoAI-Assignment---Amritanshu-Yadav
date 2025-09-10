# EvoAI — LangGraph-style agent (assignment)

Structure:
- /src: graph.py, tools.py
- /data: products.json, orders.json
- /prompts: system.md
- /tests: run_tests.py

Run tests:
1. (optional) create & activate venv
2. python tests/run_tests.py

Notes:
- order_cancel is NON-PERSISTENT (per assignment): it only enforces the 60-minute policy and returns cancel result; it does not modify orders.json.
- tests use a `now_override` hook to simulate allowed cancellation without changing system time.
