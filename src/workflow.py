from agent import get_draft
from tickets import create_ticket


def run_request(message, ask_user):
    # ask_user is a function that returns "approve" or "cancel".
    # The real app uses input(). Tests can pass a fake one.
    result = get_draft(message)

    if result["status"] == "error":
        return "ERROR: " + result["text"]
    if result["status"] == "question":
        return "MORE INFO NEEDED: " + result["text"]
    if result["status"] == "rejected":
        return "REJECTED: " + result["text"]

    draft = result["draft"]
    print("DRAFT:", draft)

    # Only the user's answer counts. Model text is never used as approval.
    answer = ask_user()
    if answer != "approve":
        return "CANCELLED: no ticket saved"

    # One ticket per request: we save once and the function ends,
    # so a second "approve" has nothing left to approve.
    try:
        ticket = create_ticket(draft["title"], draft["category"], draft["description"])
    except Exception as e:
        return "SAVE FAILED: " + str(e) + ". No ticket was saved."
    return "SAVED: ticket " + str(ticket["id"])


def ask_from_keyboard():
    return input("Approve this ticket? (approve/cancel): ").strip().lower()


if __name__ == "__main__":
    message = input("Customer message: ")
    print(run_request(message, ask_from_keyboard))
