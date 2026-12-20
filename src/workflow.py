from agent import get_draft
from tickets import create_ticket


def save_approved(state):
    # state holds the draft and a saved flag. One draft = one ticket.
    if state["saved"]:
        return "ALREADY SAVED: no duplicate ticket created"

    draft = state["draft"]
    try:
        ticket = create_ticket(draft["title"], draft["category"], draft["description"])
    except Exception as e:
        return "SAVE FAILED: " + str(e) + ". No ticket was saved."

    state["saved"] = True
    return "SAVED: ticket " + str(ticket["id"])


def run_request(message, ask_user):
    # ask_user returns "approve" or "cancel". The real app uses input().
    result = get_draft(message)

    if result["status"] == "error":
        return "ERROR: " + result["text"]
    if result["status"] == "question":
        return "MORE INFO NEEDED: " + result["text"]
    if result["status"] == "rejected":
        return "REJECTED: " + result["text"]

    print("DRAFT:", result["draft"])
    state = {"draft": result["draft"], "saved": False}

    # Only the user's answer counts. Model text is never used as approval.
    if ask_user() != "approve":
        return "CANCELLED: no ticket saved"
    return save_approved(state)


def ask_from_keyboard():
    return input("Approve this ticket? (approve/cancel): ").strip().lower()


if __name__ == "__main__":
    message = input("Customer message: ")
    print(run_request(message, ask_from_keyboard))
