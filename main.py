# Author: Minh Nguyen
"""Terminal chat followed by staff review of pickup-date requests."""

import argparse

from agent import SupportChatbot
from database import (
    all_orders,
    approve_request,
    create_tables,
    reject_request,
    waiting_requests,
)
from settings import DB_FILE, INSTRUCTIONS
from tools import PrintDeskTools


def main():
    """Run a real-model chat, or lookup-only keyword mode, then review requests."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keywords", action="store_true", help="Run without Ollama.")
    parser.add_argument("--db", default=DB_FILE, help="SQLite database file.")
    args = parser.parse_args()
    if args.keywords:
        from keyword_model import KeywordModel

        model = KeywordModel()
    else:
        from ollama_model import OllamaModel
        from settings import MODEL_NAME

        model = OllamaModel(MODEL_NAME)
    create_tables(args.db)
    bot = SupportChatbot("Piper", INSTRUCTIONS, PrintDeskTools(args.db), model)
    print(
        "Do not enter payment card numbers. Contact print-desk staff for payment help."
    )
    print("Type a message, or type quit to stop.")
    user_message = input("You: ")
    while user_message != "quit":
        print(f"{bot.name}: {bot.respond(user_message)}")
        user_message = input("You: ")
    print(f"Messages in this conversation: {len(bot.history)}")
    print("Staff review")
    for request in waiting_requests(args.db):
        number = request["number"]
        print(f"Request {number}: {request['order_id']} to {request['new_value']}")
        answer = input("Approve? yes or no: ")
        if answer == "yes":
            print(approve_request(args.db, number))
        elif answer == "no":
            print(reject_request(args.db, number))
        else:
            print(f"Request {number} is still waiting.")
    for order in all_orders(args.db):
        print(order["order_id"], order["pickup_date"])


if __name__ == "__main__":
    main()
