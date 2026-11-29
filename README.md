# Campus Print Desk Support Agent

Piper looks up print orders and service prices and collects pickup-date change
requests. Orders, service information, requests, and staff decisions are stored
in SQLite, so they remain available after the program exits.

## Run

Run these commands from this repository's root:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull granite4.1:3b
python3 main.py
```

Start the Ollama app on macOS, or run `ollama serve` in another terminal.
The CLI creates `campus_print_desk.db` from `schema.sql`.
Type `quit` to end the chat and start staff review.
Answer `yes` to approve a waiting request or `no` to reject it.
Any other answer leaves it waiting.

To use lookup-only keyword rules without Ollama:

```sh
python3 main.py --keywords
```

Keyword mode can look up orders and services. It cannot file pickup changes or
check request status. To try staff review in this mode, file a request first:

```sh
python3 -c "from database import create_tables, add_change_request; create_tables('campus_print_desk.db'); print(add_change_request('campus_print_desk.db', 'P101', '2026-12-03'))"
python3 main.py --keywords
```

Use `--db /path/to/example.db` to try a separate database. Database files are
ignored by Git; only fictional sample records in `schema.sql` are published.

## Tools and staff decisions

| Tool | Result |
| --- | --- |
| `look_up_print_order(order_id)` | Reads the order's status and pickup date |
| `check_service(name)` | Reads the service price, billing unit, and description |
| `request_pickup_change(order_id, new_date)` | Files a waiting request; does not update the order |
| `check_request(number)` | Reads whether staff approved, rejected, or have not decided a request |

Every model request passes through `PrintDeskTools.run`. Missing arguments,
unknown tools, and order IDs or dates the customer never supplied are refused.
Customer details are matched as whole words, ignoring capitalization.
Pickup changes require an exact existing order ID and a valid YYYY-MM-DD date;
cancelled orders cannot be changed.

Only staff approval updates an order. The order update and request decision
commit together. A second approval cannot apply the change again, and a rejected
request cannot later be approved.

Payment, card, and refund questions go to staff before the model is called
because they require account access and may contain payment details.
Those customer messages are not added to chat history. A card-number pattern
also blocks messages that resemble 13–19 digit card numbers, even without a
handoff keyword. Only the handoff reply is recorded.

## Files

- `database.py`: queries with placeholders, request storage, and staff decisions.
- `tools.py`: read tools, pickup requests, and argument checks.
- `agent.py`: payment handoffs and the three-round tool loop copied from Week 12.
- `fake_model.py`, `fallback_model.py`, `keyword_model.py`, `ollama_model.py`:
  model adapters; Ollama receives only the last 20 history entries in `decide`.
- `settings.py`: the business facts and default database/model names.
- `main.py`: terminal chat and staff review.
- `tests/`: database, tool, and agent tests. Tests never import Ollama.

## Verification

```sh
ruff format . && ruff check . && pytest -v
```

The Lab 14 suite has 31 passing tests. It covers schema reruns, exact IDs,
SQL input treated as text, waiting requests, approval and rejection,
transaction rollback, customer-detail checks, payment handoffs, fallback
lookups, and the tool-loop limit.

In the local-model check, Piper looked up P101 and the color-printing price,
then filed a request for P101's pickup date to become 2026-12-03. Staff
approved it. A second CLI run reported request 1 approved and retrieved the
new pickup date. This check used a separate temporary database.

The Bayside warm-up was completed outside this capstone repository; its
single test passed and SQL embedded in an ID found no order.

## Limitations

Order IDs are not proof of identity. Staff must verify requests before approval.
The CLI has no staff sign-in, and its card-number check is a pattern check,
not a guarantee that all sensitive input will be recognized.
The model can still phrase a reply incorrectly; stored records and staff
decisions are the source of truth. No files are uploaded or printed.
The Staff tab is planned for Week 15; this week's review runs in the terminal.
