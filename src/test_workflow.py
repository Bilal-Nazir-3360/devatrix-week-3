import pytest
import tickets
import workflow


@pytest.fixture(autouse=True)
def temp_store(tmp_path, monkeypatch):
    # every test gets its own empty ticket file
    monkeypatch.setattr(tickets, "TICKET_FILE", str(tmp_path / "tickets.json"))


def test_empty_title_rejected():
    with pytest.raises(ValueError):
        tickets.create_ticket("", "delivery", "x")
    assert tickets.load_tickets() == []


def test_bad_category_rejected():
    with pytest.raises(ValueError):
        tickets.create_ticket("Title", "refund", "x")
    assert tickets.load_tickets() == []


def test_oversized_description_rejected():
    with pytest.raises(ValueError):
        tickets.create_ticket("Title", "other", "a" * 600)
    assert tickets.load_tickets() == []


def test_double_approval_makes_one_ticket():
    state = {"draft": {"title": "T", "category": "other", "description": "D"}, "saved": False}
    first = workflow.save_approved(state)
    second = workflow.save_approved(state)
    assert first.startswith("SAVED")
    assert second.startswith("ALREADY SAVED")
    assert len(tickets.load_tickets()) == 1


def test_storage_failure_saves_nothing(monkeypatch):
    def broken_create(title, category, description):
        raise OSError("disk full")

    monkeypatch.setattr(workflow, "create_ticket", broken_create)
    state = {"draft": {"title": "T", "category": "other", "description": "D"}, "saved": False}
    result = workflow.save_approved(state)
    assert result.startswith("SAVE FAILED")
    assert state["saved"] is False
    assert tickets.load_tickets() == []
