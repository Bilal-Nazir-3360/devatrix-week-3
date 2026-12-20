import json
import os

TICKET_FILE = "tickets.json"
CATEGORIES = ["delivery", "damaged_item", "other"]
MAX_TITLE = 100
MAX_DESCRIPTION = 500


def load_tickets():
    if not os.path.exists(TICKET_FILE):
        return []
    with open(TICKET_FILE) as f:
        return json.load(f)


def check_ticket(title, category, description):
    # returns an error message, or None if everything is fine
    if not title or not title.strip():
        return "Title is empty"
    if not description or not description.strip():
        return "Description is empty"
    if category not in CATEGORIES:
        return "Category must be one of: " + ", ".join(CATEGORIES)
    if len(title) > MAX_TITLE:
        return "Title is too long (max " + str(MAX_TITLE) + ")"
    if len(description) > MAX_DESCRIPTION:
        return "Description is too long (max " + str(MAX_DESCRIPTION) + ")"
    return None


def create_ticket(title, category, description):
    error = check_ticket(title, category, description)
    if error:
        raise ValueError(error)

    tickets = load_tickets()
    ticket = {
        "id": len(tickets) + 1,
        "title": title,
        "category": category,
        "description": description,
    }
    tickets.append(ticket)

    with open(TICKET_FILE, "w") as f:
        json.dump(tickets, f, indent=2)
    return ticket
