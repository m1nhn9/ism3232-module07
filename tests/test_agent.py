import sys

import database
from agent import SupportChatbot
from fake_model import FakeModel
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from tools import PrintDeskTools


class SilentModel:
    """Return the same missing-answer signal as an unavailable real model."""

    def decide(self, instructions, history, tools):
        return None


def make_bot(tmp_path, model):
    db = tmp_path / "test.db"
    database.create_tables(db)
    return SupportChatbot("Piper", "Be clear.", PrintDeskTools(db), model)


def ask(name, arguments):
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_database(tmp_path):
    bot = make_bot(
        tmp_path,
        FakeModel(
            [
                ask("look_up_print_order", {"order_id": "P101"}),
                {"text": "Your job is processing."},
            ]
        ),
    )
    assert bot.respond("Is P101 finished?") == "Your job is processing."
    assert bot.history[1]["role"] == "tool"
    assert "P101 is processing" in bot.history[1]["content"]


def test_made_up_date_never_reaches_database(tmp_path):
    bot = make_bot(
        tmp_path,
        FakeModel(
            [
                ask(
                    "request_pickup_change",
                    {"order_id": "P101", "new_date": "2026-12-01"},
                ),
                {"text": "What date?"},
            ]
        ),
    )
    bot.respond("Move P101")
    assert "has not given that date" in bot.history[1]["content"]
    assert database.waiting_requests(bot.tools.db_file) == []


def test_complete_change_is_queued_once(tmp_path):
    bot = make_bot(
        tmp_path,
        FakeModel(
            [
                ask(
                    "request_pickup_change",
                    {"order_id": "P101", "new_date": "2026-12-01"},
                ),
                {"text": "Waiting for staff."},
            ]
        ),
    )
    bot.respond("Move P101 to 2026-12-01")
    assert len(database.waiting_requests(bot.tools.db_file)) == 1
    assert database.find_order(bot.tools.db_file, "P101")["pickup_date"] == "2026-11-24"


def test_payment_handoff_never_reaches_model_or_history(tmp_path):
    bot = make_bot(tmp_path, FakeModel([]))
    message = "My card is 4111 1111 1111 1111"
    assert "staff" in bot.respond(message)
    assert bot.model.calls == 0
    assert message not in str(bot.history)
    assert "4111" not in str(bot.history)


def test_card_like_input_is_blocked_without_a_keyword(tmp_path):
    bot = make_bot(tmp_path, FakeModel([]))
    assert "staff" in bot.respond("4111-1111-1111-1111")
    assert bot.model.calls == 0
    assert "4111" not in str(bot.history)


def test_tool_loop_stops_after_three_rounds(tmp_path):
    request = ask("look_up_print_order", {"order_id": "P101"})
    bot = make_bot(tmp_path, FakeModel([request] * 3))
    assert "human agent" in bot.respond("Where is P101?")
    assert bot.model.calls == 3


def test_fallback_lookup_works_without_ollama(tmp_path):
    bot = make_bot(tmp_path, FallbackModel(SilentModel(), KeywordModel()))
    assert "P101 is processing" in bot.respond("Where is print order P101?")


def test_primary_answer_is_kept_without_calling_fallback(tmp_path):
    fallback = FakeModel([])
    bot = make_bot(tmp_path, FallbackModel(FakeModel([{"text": "Hello."}]), fallback))
    assert bot.respond("hello") == "Hello."
    assert fallback.calls == 0


def test_no_answer_gets_safe_reply_and_imports_stay_offline(tmp_path):
    bot = make_bot(tmp_path, SilentModel())
    assert "try again" in bot.respond("hello")
    assert "ollama_model" not in sys.modules
    assert "ollama" not in sys.modules
