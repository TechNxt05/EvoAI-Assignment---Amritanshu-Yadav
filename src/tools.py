# src/tools.py
import json
import os
import re
from datetime import datetime, timezone
from typing import List, Dict, Optional, Any

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

def _load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_products() -> List[Dict[str, Any]]:
    return _load_json(os.path.join(DATA_DIR, "products.json"))

def load_orders() -> List[Dict[str, Any]]:
    return _load_json(os.path.join(DATA_DIR, "orders.json"))

def product_search(query: str = "", price_max: Optional[float] = None, tags: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    products = load_products()
    q = (query or "").lower()
    q_tokens = re.findall(r"\w+", q)
    tags = [t.lower() for t in (tags or [])]

    results = []
    for p in products:
        title = p.get("title", "").lower()
        p_tags = [t.lower() for t in p.get("tags", [])]

        # Price filter
        if price_max is not None and p.get("price", 0) > price_max:
            continue

        # Tag match if tags provided
        tag_match = False
        if tags:
            for t in tags:
                if t in p_tags or t in title:
                    tag_match = True
                    break

        # Token match (any token present in title or tags)
        token_match = False
        if q_tokens:
            for tok in q_tokens:
                if tok in title or any(tok in pt for pt in p_tags):
                    token_match = True
                    break

        # Include product if:
        # - tags provided and matched OR
        # - token matched OR
        # - no tags and no query (fallback: include everything within price)
        if (tags and tag_match) or token_match or (not tags and not q_tokens):
            results.append(p)

    return sorted(results, key=lambda x: x.get("price", 0))

def size_recommender(size_hint: str) -> Dict[str, str]:
    s = (size_hint or "").lower()
    if "between m" in s and "l" in s:
        return {"recommended_size": "M", "reason": "Between M and L; recommending M for safe fit"}
    for sz in ["xs", "s", "m", "l", "xl"]:
        if sz in s:
            return {"recommended_size": sz.upper(), "reason": f"User requested {sz.upper()}"}
    return {"recommended_size": "M", "reason": "Default recommendation"}

def eta(zip_code: str) -> Dict[str, Any]:
    z = (zip_code or "").strip()
    if z.startswith("56"):
        return {"eta_window_days": [2, 3], "explanation": "Local hub within 2-3 days"}
    return {"eta_window_days": [3, 5], "explanation": "Standard 3-5 days"}

def _normalize_order_id(oid: Optional[str]) -> Optional[str]:
    if oid is None:
        return None
    return oid.strip().upper()

def _normalize_email(email: Optional[str]) -> Optional[str]:
    if email is None:
        return None
    return email.strip().lower()

def order_lookup(order_id: Optional[str], email: Optional[str]) -> Optional[Dict[str, Any]]:
    if not order_id or not email:
        return None
    order_id_n = _normalize_order_id(order_id)
    email_n = _normalize_email(email)
    orders = load_orders()

    # Exact match on both
    for o in orders:
        if _normalize_order_id(o.get("order_id")) == order_id_n and _normalize_email(o.get("email")) == email_n:
            return o

    # Fallback: return order_id match (hint)
    for o in orders:
        if _normalize_order_id(o.get("order_id")) == order_id_n:
            hint = o.copy()
            hint["_near_match_email"] = o.get("email")
            return hint

    return None

def order_cancel(order_id: str, now: datetime) -> Dict[str, Any]:
    """
    NON-PERSISTENT (assignment-scope): enforce 60-minute rule only; do not modify files.
    """
    order_id_n = _normalize_order_id(order_id)
    for o in load_orders():
        if _normalize_order_id(o.get("order_id")) == order_id_n:
            created = datetime.fromisoformat(o["created_at"].replace("Z", "+00:00"))
            minutes = (now - created).total_seconds() / 60.0
            if minutes <= 60:
                return {"canceled": True, "reason": f"Order created {int(minutes)} minutes ago; within 60-minute cancellation window."}
            else:
                return {"canceled": False, "reason": f"Order created {int(minutes)} minutes ago; exceeds 60-minute cancellation policy."}
    return {"canceled": False, "reason": "Order not found."}
