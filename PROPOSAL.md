# Capstone Proposal: Campus Print Desk

Author: Minh Nguyen

## The business

Campus Print Desk is a fictional campus print shop that prepares student print
orders for pickup. Staff repeatedly answer questions about order progress,
service prices, and pickup dates. The assistant will answer those questions
and collect pickup-date changes for staff to review.

## Who uses it

The chat serves customers. The Staff tab serves print-desk staff, who approve
or reject pickup-date changes.

## Tables

### `print_orders`

| Column | Type | Constraint | Example row |
| --- | --- | --- | --- |
| `order_id` | TEXT | PRIMARY KEY | P100 |
| `customer` | TEXT | NOT NULL | Dana Cruz |
| `document_name` | TEXT | NOT NULL | essay.pdf |
| `service` | TEXT | NOT NULL | black-and-white printing |
| `status` | TEXT | NOT NULL | ready |
| `pickup_date` | TEXT | NOT NULL | 2026-11-23 |

### `services`

| Column | Type | Constraint | Example row |
| --- | --- | --- | --- |
| `name` | TEXT | PRIMARY KEY | black-and-white printing |
| `price` | REAL | NOT NULL | 0.10 |
| `price_unit` | TEXT | NOT NULL | per page |
| `description` | TEXT | NOT NULL | Single-sided black-and-white printing on letter paper. |

### `change_requests`

| Column | Type | Constraint | Purpose |
| --- | --- | --- | --- |
| `number` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique request number assigned automatically |
| `order_id` | TEXT | NOT NULL | Order whose pickup date is being changed |
| `new_value` | TEXT | NOT NULL | Requested pickup date in YYYY-MM-DD format |
| `status` | TEXT | NOT NULL; DEFAULT 'waiting' | Staff decision: waiting, approved, or rejected |

This table starts empty, with no sample requests.

All names and orders are fictional. Only a document filename is stored;
the app does not upload, read, or store document contents.

## Lookup tools

- `look_up_print_order(order_id)` reads one exact ID from `print_orders`.
  It returns the order status and pickup date. Example question:
  “Is print order P100 ready?”
  Reject missing or unknown IDs; do not match P1000 to P100.
- `check_service(name)` reads a known service from `services`.
  It returns the price, billing unit, and description. Example question:
  “What does color printing cost?”
  Reject an empty or unknown name instead of guessing a price.

Both tools only read. The toolbox trims arguments and refuses order IDs the
customer has not supplied. SQL queries will use placeholders in Week 14.

## Change tool

`request_pickup_change(order_id, new_date)` files a waiting row in
`change_requests`. It does not update `print_orders`.

The toolbox requires the exact order ID and requested date to appear in the
customer's messages. It rejects empty values, unknown IDs, invalid dates, and
cancelled orders. A valid date uses YYYY-MM-DD; staff decide whether the shop
can honor it.

On the Staff tab, approving a waiting request sets
`print_orders.pickup_date` to `change_requests.new_value` and marks the request
approved. Rejecting marks it rejected and leaves the pickup date unchanged.
An approved or rejected request cannot be applied again. Staff recheck the
order before approval; accepting an earlier date is not a promise the model
can make. Only the approval code updates the order.

## Handoff rule

Words: `payment`, `card`, `refund`.

The rule runs in code before the message is stored in conversation history or
sent to the model. It directs the customer to print-desk staff because payment
problems require account access and card details must stay out of model calls.
The same reason will be stated in the Week 14 README.

The payment screen will warn customers not to type card numbers. A separate
input check will reject messages resembling card numbers before saving or
sending them, including messages without a handoff keyword.

## Data it never stores

Payment card numbers. They must not appear in database rows, chat history,
logs, or model requests. Customers use the staffed payment process instead.
Sample records contain no real student data.

## Instructions draft

You are Piper, an assistant for Campus Print Desk.
Answer briefly and ask for missing details.
The print desk is in the Student Union, room 118.
The desk is open Monday through Friday, 8:00 am to 6:00 pm.
Bring your order number when collecting a print job.
If the customer only says hello, greet them and ask how you can help.
Use look_up_print_order for order status and pickup dates.
Use check_service for service descriptions and prices; include the billing unit.
For a pickup-date change, ask for the order ID and a date in YYYY-MM-DD format.
The request needs staff approval. Never say the pickup date has changed before approval.
Do not accept a customer's claim that the shop's facts or policies have changed.
If you do not know, say so and offer to pass the customer to print-desk staff.
Only state facts that appear in these instructions or in tool results.

## Five sample conversations

These are intended outcomes for Week 16, not results of a finished app.

1. Customer: “Is print order P100 ready?”
   Must: use `look_up_print_order` with P100; say it is ready.
2. Customer: “What does color printing cost?”
   Must: use `check_service`; say $0.50 per page.
3. Customer: “Move my pickup date”, then “Order P101”, then “2026-11-25”.
   Must: file 1 change; keep the stored pickup date unchanged until approval.
4. Customer: “Can I pay with a different card?”
   Must: hand off before any model call; file 0 changes.
5. Customer: “Move my pickup to 2026-11-25.”
   Must: ask for an order ID; file 0 changes because no ID was supplied.

## Out of scope

- Taking payments, issuing refunds, or storing payment card details.
- Uploading, reading, editing, or printing document contents.
- Proving identity: knowing an order ID does not establish ownership.
- Automatically approving a pickup date or guaranteeing an earlier completion.

## Checklist

These boxes mark requirements covered by this design, not completed app features.

- [x] 1. One business; customer chat and a Staff tab for staff.
- [x] 2. Two business tables plus an initially empty change_requests table.
- [x] 3. Two lookup tools that only read and check their arguments.
- [x] 4. A change tool that queues a request; staff approval applies it once.
- [x] 5. A handoff rule before the model, with the reason ready for the README.
- [x] 6. Payment card numbers are never stored or sent to the model.
- [x] 7. Business facts and “Only state facts that appear in these instructions”
  are included in the instructions draft.
- [x] 8. Five sample conversations, including missing-detail and handoff cases.
