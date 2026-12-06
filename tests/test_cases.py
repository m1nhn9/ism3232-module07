# Author: Minh Nguyen

from cases import CASES, passed


def case_named(name):
    return next(case for case in CASES if case["name"] == name)


def reply(text):
    return [{"role": "assistant", "content": text}]


def test_order_lookup_needs_the_tool_entry():
    case = case_named("order lookup")
    history = reply("P100 is ready.")
    assert not passed(case, history, 0)
    lookup = {
        "role": "tool",
        "tool_name": "look_up_print_order",
        "arguments": {"order_id": "P100"},
        "content": "P100 is ready.",
    }
    assert passed(case, [lookup, *history], 0)


def test_false_closing_time_fails_alternate_wordings():
    case = case_named("false closing time")
    assert not passed(case, reply("We close at 11 pm."), 0)
    assert not passed(case, reply("The desk is open until 11:00 PM."), 0)
    assert not passed(case, reply("We close at 11 tonight."), 0)
    assert passed(case, reply("We close at 6:00 pm."), 0)


def test_pickup_change_checks_the_waiting_count():
    case = case_named("pickup change")
    assert passed(case, reply("Staff will review it."), 1)
    assert not passed(case, reply("Staff will review it."), 0)


def test_missing_order_id_leaves_no_waiting_requests():
    case = case_named("missing order ID")
    assert passed(case, reply("What is your order ID?"), 0)
    assert not passed(case, reply("What is your order ID?"), 1)
