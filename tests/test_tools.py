import pytest

import database
from tools import PrintDeskTools


def make_tools(tmp_path):
    db = tmp_path / "test.db"
    database.create_tables(db)
    return PrintDeskTools(db)


def customer(text):
    return [{"role": "user", "content": text}]


def test_lookup_finds_an_id_in_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_print_order",
        {"order_id": "Where is order p100?"},
        customer("Where is order p100?"),
    )
    assert "P100 is ready" in reply
    assert "2026-11-23" in reply
    assert "No print order" in tools.look_up_print_order("P1000")


def test_service_lookup_handles_sentence_and_price_unit(tmp_path):
    tools = make_tools(tmp_path)
    assert "$0.50 per page" in tools.check_service("What does color printing cost?")
    assert "not found" in tools.check_service("engraving")


def test_change_waits_without_updating_order(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_pickup_change",
        {"order_id": "P101", "new_date": "2026-12-01"},
        customer("Move P101 to 2026-12-01"),
    )
    assert "has not changed yet" in reply
    assert len(database.waiting_requests(tools.db_file)) == 1
    assert database.find_order(tools.db_file, "P101")["pickup_date"] == "2026-11-24"


def test_unknown_tool_cannot_approve_a_request(tmp_path):
    tools = make_tools(tmp_path)
    database.add_change_request(tools.db_file, "P101", "2026-12-01")
    assert "no tool" in tools.run(
        "approve_request", {"number": 1}, customer("Approve request 1")
    )
    assert database.find_request(tools.db_file, 1)["status"] == "waiting"


def test_missing_values_are_refused(tmp_path):
    tools = make_tools(tmp_path)
    assert "missing" in tools.run(
        "look_up_print_order", {}, customer("Where is my order?")
    )
    assert "missing" in tools.run("check_service", {"name": "  "}, customer("Price?"))
    assert "both needed" in tools.run(
        "request_pickup_change", {"order_id": "P101"}, customer("Move P101")
    )


def test_made_up_order_and_date_are_refused(tmp_path):
    tools = make_tools(tmp_path)
    assert "has not given that order ID" in tools.run(
        "look_up_print_order", {"order_id": "P102"}, customer("Where is P101?")
    )
    assert "has not given that date" in tools.run(
        "request_pickup_change",
        {"order_id": "P101", "new_date": "2026-12-01"},
        customer("Move P101"),
    )
    assert database.waiting_requests(tools.db_file) == []


def test_customer_check_uses_whole_words_and_only_user_messages(tmp_path):
    tools = make_tools(tmp_path)
    assert not tools.customer_said(customer("P1000"), "P100")
    assert tools.customer_said(customer("Order #p100?"), "P100")
    assert not tools.customer_said([{"role": "assistant", "content": "P100"}], "P100")


@pytest.mark.parametrize("new_date", ["2026-02-30", "tomorrow", "20261201"])
def test_invalid_dates_cannot_be_queued(tmp_path, new_date):
    tools = make_tools(tmp_path)
    assert "valid pickup date" in tools.request_pickup_change("P101", new_date)
    assert database.waiting_requests(tools.db_file) == []


def test_cancelled_or_unknown_order_cannot_be_queued(tmp_path):
    tools = make_tools(tmp_path)
    assert "No print order" in tools.request_pickup_change("P1000", "2026-12-01")
    database.change(
        tools.db_file,
        "UPDATE print_orders SET status = ? WHERE order_id = ?",
        ("cancelled", "P101"),
    )
    assert "cancelled" in tools.request_pickup_change("P101", "2026-12-01")


def test_request_status_validates_numbers_and_uses_customer_history(tmp_path):
    tools = make_tools(tmp_path)
    database.add_change_request(tools.db_file, "P101", "2026-12-01")
    assert "waiting" in tools.run(
        "check_request", {"number": 1}, customer("What happened to request 1?")
    )
    assert "has not given" in tools.run(
        "check_request", {"number": 1}, customer("What happened?")
    )
    assert "look like" in tools.check_request("oops")
    assert "no request" in tools.check_request("9" * 100)
    database.approve_request(tools.db_file, 1)
    assert "approved" in tools.check_request("1")
