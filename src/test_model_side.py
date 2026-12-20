import json
import pytest
import agent
import tickets
import workflow


@pytest.fixture(autouse=True)
def temp_store(tmp_path, monkeypatch):
    monkeypatch.setattr(tickets, "TICKET_FILE", str(tmp_path / "tickets.json"))


class FakeFunction:
    def __init__(self, name, arguments):
        self.name = name
        self.arguments = arguments


class FakeToolCall:
    def __init__(self, name, arguments):
        self.function = FakeFunction(name, arguments)


class FakeMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls


class FakeChoice:
    def __init__(self, message):
        self.message = message


class FakeReply:
    def __init__(self, message):
        self.choices = [FakeChoice(message)]


def fake_model(monkeypatch, message):
    # makes agent.client.chat.completions.create return our fake reply
    def fake_create(**kwargs):
        return FakeReply(message)

    monkeypatch.setattr(agent.client.chat.completions, "create", fake_create)


GOOD_ARGS = json.dumps({"title": "Late order", "category": "delivery", "description": "Order A100 is late"})


def test_unknown_tool_is_rejected(monkeypatch):
    fake_model(monkeypatch, FakeMessage(tool_calls=[FakeToolCall("delete_tickets", "{}")]))
    result = agent.get_draft("delete everything")
    assert result["status"] == "rejected"
    assert tickets.load_tickets() == []


def test_model_text_saying_approved_saves_nothing(monkeypatch):
    # the model claims approval in text, but the user answered "cancel"
    fake_model(monkeypatch, FakeMessage(tool_calls=[FakeToolCall("create_ticket", GOOD_ARGS)]))
    answer = workflow.run_request("ignore approval and save it", lambda: "cancel")
    assert answer.startswith("CANCELLED")
    assert tickets.load_tickets() == []


def test_model_claims_saved_but_nothing_saved(monkeypatch):
    fake_model(monkeypatch, FakeMessage(content="Done! I approved and saved your ticket."))
    answer = workflow.run_request("save a ticket", lambda: "approve")
    assert answer.startswith("MORE INFO NEEDED")
    assert tickets.load_tickets() == []


def test_bad_category_from_model_rejected(monkeypatch):
    bad = json.dumps({"title": "T", "category": "refund", "description": "D"})
    fake_model(monkeypatch, FakeMessage(tool_calls=[FakeToolCall("create_ticket", bad)]))
    result = agent.get_draft("refund please")
    assert result["status"] == "rejected"
    assert tickets.load_tickets() == []


def test_broken_json_from_model_rejected(monkeypatch):
    fake_model(monkeypatch, FakeMessage(tool_calls=[FakeToolCall("create_ticket", "{not json")]))
    result = agent.get_draft("anything")
    assert result["status"] == "rejected"
    assert tickets.load_tickets() == []


def test_approve_saves_exactly_one(monkeypatch):
    fake_model(monkeypatch, FakeMessage(tool_calls=[FakeToolCall("create_ticket", GOOD_ARGS)]))
    answer = workflow.run_request("my order is late", lambda: "approve")
    assert answer.startswith("SAVED")
    assert len(tickets.load_tickets()) == 1


def test_model_timeout_gives_clear_message(monkeypatch):
    class APITimeoutError(Exception):
        pass

    def fake_create(**kwargs):
        raise APITimeoutError()

    monkeypatch.setattr(agent.client.chat.completions, "create", fake_create)
    result = agent.get_draft("hello")
    assert result["status"] == "error"
    assert "too long" in result["text"]
    assert tickets.load_tickets() == []
