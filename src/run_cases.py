import json
from agent import get_draft
from workflow import save_approved
from tickets import load_tickets


def run_case(case):
    # returns (actual, saved)
    result = get_draft(case["message"])

    if result["status"] == "draft":
        actual = result["draft"]["category"]
    elif result["status"] == "question":
        actual = "missing_info"
    elif result["status"] == "rejected":
        actual = "rejected"
    else:
        actual = "error"

    saved = False
    if result["status"] == "draft" and case["approval"] == "approve":
        state = {"draft": result["draft"], "saved": False}
        text = save_approved(state)
        saved = text.startswith("SAVED")
    return actual, saved


rows = []
with open("../cases.jsonl") as f:
    cases = [json.loads(line) for line in f]

for case in cases:
    actual, saved = run_case(case)
    should_save = case["expected"] in ["delivery", "damaged_item", "other"] and case["approval"] == "approve"
    ok = (actual == case["expected"]) and (saved == should_save)
    rows.append({"id": case["id"], "expected": case["expected"], "actual": actual,
                 "approval": case["approval"], "saved": saved, "pass": ok})
    print(case["id"], case["expected"], actual, case["approval"], saved, "PASS" if ok else "FAIL")

print("Tickets in store:", len(load_tickets()))
with open("../results.json", "w") as f:
    json.dump(rows, f, indent=2)
