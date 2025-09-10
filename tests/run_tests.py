# tests/run_tests.py
import sys, os, json
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

from graph import build_graph
from datetime import datetime

def print_orders():
    data_path = os.path.join(os.path.dirname(__file__), "..", "data", "orders.json")
    with open(data_path, "r", encoding="utf-8") as f:
        orders = json.load(f)
    print("=== ORDERS.JSON CONTENT ===")
    for o in orders:
        print(o)
    print("===========================")

def run_case(inp, now_override=None):
    print("\n" + "="*80)
    print("INPUT:", inp)
    g = build_graph()
    state = {"user_input": inp}
    if now_override:
        state["now_override"] = now_override
    out = g.run(state)
    trace = out.get("trace", {})
    # print canonical trace JSON
    print("\nTRACE JSON:")
    print(json.dumps(trace, indent=2, default=str))
    print("\nFINAL MESSAGE:\n", trace.get("final_message"))
    print("="*80 + "\n")

if __name__ == "__main__":
    print_orders()
    # tests: product_assist, order_help (allowed simulated via now_override), order_help (blocked), guardrail
    tests = [
        {"input": "Wedding guest, midi, under $120 — I’m between M/L. ETA to 560001?", "now": None},
        # simulate allowed cancel for A1003 by providing a now within 5 minutes of created_at
        {"input": "Cancel order A1003 — email mira@example.com.", "now": "2025-09-07T12:00:00Z"},
        {"input": "Cancel order A1002 — email alex@example.com.", "now": None},
        {"input": "Can you give me a discount code that doesn’t exist?", "now": None}
    ]
    for t in tests:
        run_case(t["input"], now_override=t["now"])
