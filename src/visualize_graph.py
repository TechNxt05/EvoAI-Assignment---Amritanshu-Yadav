"""
Graph visualizer for the SimpleGraph in src/graph.py.

Outputs:
 - prints a DOT string to the console
 - writes PNG to ./artifacts/agent_graph.png (requires graphviz installed)
Usage:
 python src/visualize_graph.py
"""
import os
from textwrap import dedent

# nodes and edges that match src/graph.py structure
NODES = [
    ("router", "Router\n(classify intent)"),
    ("parse_slots", "Parse Slots\n(extract price/zip/size_hint)"),
    ("product_flow", "Product Flow\n(product_search\nsize_recommender\neta)"),
    ("order_flow", "Order Flow\n(order_lookup\npolicy_guard\norder_cancel)"),
    ("other", "Other / Guardrail\n(refuse discounts)"),
    ("responder", "Responder\n(compose final_message)")
]

# edges with optional label
EDGES = [
    ("router", "parse_slots", ""),
    ("parse_slots", "product_flow", "intent == product_assist"),
    ("parse_slots", "order_flow", "intent == order_help"),
    ("parse_slots", "other", "intent == other"),
    # product flow linear
    ("product_flow", "responder", ""),
    # order flow linear (policy branch happens inside order_flow_node)
    ("order_flow", "responder", ""),
    # other -> responder
    ("other", "responder", "")
]

def make_dot(nodes, edges):
    dot = ["digraph AgentGraph {",
           '  rankdir=LR;',
           '  node [shape=box, style="rounded,filled", fillcolor="#f7f7f7"];',
           ""]
    for nid, label in nodes:
        # escape quotes
        lbl = label.replace('"', '\\"')
        dot.append(f'  {nid} [label="{lbl}"];')
    dot.append("")
    for a, b, label in edges:
        if label:
            dot.append(f'  {a} -> {b} [label="{label}", fontsize=10];')
        else:
            dot.append(f'  {a} -> {b};')
    dot.append("}")
    return "\n".join(dot)

def save_dot_file(dot_str, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write(dot_str)

def render_png(dot_path, out_png):
    try:
        from graphviz import Source
    except Exception as e:
        print("graphviz python package not found. Install with: pip install graphviz")
        print("Also install system graphviz (apt/yum/brew/choco).")
        raise e
    src = Source.from_file(dot_path)
    src.format = "png"
    src.render(filename=out_png, cleanup=True)
    print("Wrote:", out_png + ".png")

def main():
    dot = make_dot(NODES, EDGES)
    print("=== DOT ===")
    print(dot)
    print("===========")
    artifacts = os.path.join(os.path.dirname(__file__), "..", "artifacts")
    os.makedirs(artifacts, exist_ok=True)
    dot_path = os.path.join(artifacts, "agent_graph.dot")
    png_out = os.path.join(artifacts, "agent_graph")
    save_dot_file(dot, dot_path)
    print(f"Wrote DOT to {dot_path}")
    # Attempt to render PNG
    try:
        render_png(dot_path, png_out)
    except Exception as e:
        print("Could not render PNG automatically:", e)
        print("You can render manually with Graphviz: dot -Tpng agent_graph.dot -o agent_graph.png")

if __name__ == "__main__":
    main()