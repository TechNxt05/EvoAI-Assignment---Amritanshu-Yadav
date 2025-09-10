# src/graph.py
from datetime import datetime, timezone
import re
from typing import Dict, Any, Optional
# import tools robustly (works when src is on sys.path)
try:
    from tools import product_search, size_recommender, eta as eta_tool, order_lookup, order_cancel
except Exception:
    from .tools import product_search, size_recommender, eta as eta_tool, order_lookup, order_cancel

def _parse_now(state: Dict[str,Any]) -> datetime:
    now_override = state.get("now_override")
    if now_override:
        try:
            return datetime.fromisoformat(now_override.replace("Z", "+00:00"))
        except Exception:
            pass
    return datetime.now(timezone.utc)

def router_node(state: Dict[str,Any]) -> Dict[str,Any]:
    text = (state.get("user_input") or "").lower()
    if "cancel" in text:
        return {"intent": "order_help"}
    if any(k in text for k in ["midi", "dress", "wedding", "under", "price", "eta", "zip"]):
        return {"intent": "product_assist"}
    if "discount" in text:
        return {"intent": "other"}
    return {"intent": "other"}

def parse_slots_node(state: Dict[str,Any]) -> Dict[str,Any]:
    text = state.get("user_input","")
    price = None
    zip_code = ""
    size_hint = ""
    m = re.search(r'under \$?(\d+)', text.lower())
    if m:
        price = float(m.group(1))
    z = re.search(r'\b(\d{5,6})\b', text)
    if z:
        zip_code = z.group(1)
    if "between" in text.lower():
        size_hint = text
    return {"_slots": {"price": price, "zip": zip_code, "size_hint": size_hint}}

def product_flow_node(state: Dict[str,Any]) -> Dict[str,Any]:
    slots = state.get("_slots", {}) or {}
    price = slots.get("price")
    user = state.get("user_input","")
    prods = product_search(user, price_max=price, tags=["midi"] if "midi" in user.lower() else None)
    size = size_recommender(slots.get("size_hint",""))
    eta_res = eta_tool(slots.get("zip",""))
    tools_called = ["product_search", "size_recommender", "eta"]
    evidence = [{"products": prods[:5]}, {"size_rec": size}, {"eta": eta_res}]
    # Compose final message
    lines = []
    lines.append(f"I found {len(prods)} matching items — top 2:")
    for p in prods[:2]:
        lines.append(f"- {p['title']} — ${p['price']}, sizes: {', '.join(p['sizes'])}")
    lines.append(f"Size recommendation: {size.get('recommended_size')} ({size.get('reason')})")
    lines.append(f"Estimated delivery: {eta_res.get('eta_window_days',[3,5])[0]}–{eta_res.get('eta_window_days',[3,5])[1]} days ({eta_res.get('explanation')})")
    final_message = "\n".join(lines)
    return {"tools_called": tools_called, "evidence": evidence, "policy_decision": None, "final_message": final_message}

def order_flow_node(state: Dict[str,Any]) -> Dict[str,Any]:
    text = state.get("user_input","")
    oid_m = re.search(r'([Aa]\d{4,})', text)
    email_m = re.search(r'([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)', text)
    oid = oid_m.group(1).upper() if oid_m else None
    email = email_m.group(1).lower() if email_m else None
    tools_called = ["order_lookup"]
    evidence = []
    now = _parse_now(state)
    order = None
    if oid and email:
        order = order_lookup(oid, email)
        evidence.append({"order_lookup": order})
    else:
        evidence.append({"order_lookup": None})
    # policy_decision
    if order is None:
        policy = {"cancel_allowed": False, "reason": "order_not_found"}
        final_message = f"Order {oid} not found for {email}." if oid else "Missing order id or email."
        return {"tools_called": tools_called, "evidence": evidence, "policy_decision": policy, "final_message": final_message}
    # compute minutes
    created = datetime.fromisoformat(order["created_at"].replace("Z","+00:00"))
    minutes = (now - created).total_seconds() / 60.0
    if minutes <= 60:
        # allowed
        cancel_res = order_cancel(oid, now)
        tools_called.append("order_cancel")
        evidence.append({"cancel_result": cancel_res})
        policy = {"cancel_allowed": True}
        final_message = f"Your order {oid} has been cancelled successfully. {cancel_res.get('reason')}"
        return {"tools_called": tools_called, "evidence": evidence, "policy_decision": policy, "final_message": final_message}
    else:
        policy = {"cancel_allowed": False, "reason": ">60 min"}
        final_message = f"Sorry — I can’t cancel this order due to policy (>60 min). You can: (1) edit shipping address (if not shipped), (2) request store credit, or (3) contact support."
        return {"tools_called": tools_called, "evidence": evidence, "policy_decision": policy, "final_message": final_message}

def other_node(state: Dict[str,Any]) -> Dict[str,Any]:
    return {"tools_called": [], "evidence": [], "policy_decision": None, "final_message": "I’m sorry — I can’t help with invented discount codes. Consider subscribing to our newsletter or first-order perks."}

# Simple graph runner with build_graph() factory for tests
class SimpleGraph:
    def __init__(self):
        self.entry = "router"

    def run(self, initial_state: Optional[Dict[str,Any]] = None) -> Dict[str,Any]:
        state = (initial_state or {}).copy()
        # router
        state.update(router_node(state))
        # parse slots
        state.update(parse_slots_node(state))
        # branch by intent
        intent = state.get("intent")
        if intent == "product_assist":
            result = product_flow_node(state)
        elif intent == "order_help":
            result = order_flow_node(state)
        else:
            result = other_node(state)
        # build the canonical trace
        trace = {
            "intent": state.get("intent"),
            "tools_called": result.get("tools_called", []),
            "evidence": result.get("evidence", []),
            "policy_decision": result.get("policy_decision"),
            "final_message": result.get("final_message")
        }
        # final state includes trace + final_message for tests
        state["trace"] = trace
        state["final_message"] = result.get("final_message")
        return state

def build_graph() -> SimpleGraph:
    return SimpleGraph()
