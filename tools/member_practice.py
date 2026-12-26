"""Your own tool for the mini challenge. Wait for the presenter before you start."""

import json
from pathlib import Path

from strands import tool

from agent import rag

# The data your tool can use:
#   the menu:        rag.list_items(rag.ensure_index())
#   the member data: json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
#                    (open data/members.xlsx to see what is inside)
MEMBERS_FILE = Path(__file__).resolve().parent.parent / "data" / "members.json"


@tool
def check_points(member_id: str) -> dict:
    """Show a member's points and the coupons they can swap them for.

    Call it when a member asks about their points or coupons. `member_id`
    looks like NRM-001. If the user gives no member ID, ask for it.
    """
    data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    for member in data["members"]:
        if member["member_id"] == member_id.upper().strip():
            points = member["points_balance"]
            coupons = [c["code"] for c in data["program"]["coupons"] if c["points"] <= points]
            return {"name": member["name"], "points": points, "coupons_you_can_use": coupons}
    return {"message"}

@tool
def top_member() -> dict:
    """Show the member with the most points.

    Call it when a user asks who has the most points.
    """
    data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    top = max(data["members"], key=lambda m: m["points_balance"])
    return {"name": top["name"], "member_id": top["member_id"], "points": top["points_balance"]}

@tool
def get_member_loyalty_level(member_id: str) -> dict:
    """Show a member's loyalty level.

    Call it when a member asks about their loyalty level. `member_id`
    looks like NRM-001. If the user gives no member ID, ask for it.
    """
    data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    for member in data["members"]:
        if member["member_id"] == member_id.upper().strip():
            return {"name": member["name"], "loyalty_level": member["loyalty_level"]}
    return {"message": "Member not found."}