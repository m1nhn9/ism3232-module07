# Author: Minh Nguyen
"""Checked read tools and pickup requests for Campus Print Desk."""

from datetime import date

import database


class PrintDeskTools:
    """Run only known tools with complete, customer-supplied arguments."""

    def __init__(self, db_file):
        """Keep the database used by these tools."""
        self.db_file = db_file

    def tool_list(self):
        """Describe allowed methods to the model without calling them."""
        return [
            self.look_up_print_order,
            self.check_service,
            self.request_pickup_change,
            self.check_request,
        ]

    def look_up_print_order(self, order_id):
        """Look up a print order's status and scheduled pickup date.

        Args:
            order_id: The print order ID, like P100.
        """
        for word in order_id.upper().split():
            order = database.find_order(self.db_file, word.strip("?.!,#"))
            if order is not None:
                return (
                    f"Print order {order['order_id']} is {order['status']}. "
                    f"Pickup date: {order['pickup_date']}."
                )
        return "No print order with that ID was found. Order IDs look like P100."

    def check_service(self, name):
        """Look up a printing service's price, billing unit, and description.

        Args:
            name: The service name, like color printing or spiral binding.
        """
        for known in database.service_names(self.db_file):
            if self.words(known) in self.words(name):
                service = database.find_service(self.db_file, known)
                return (
                    f"{service['name']}: ${service['price']:.2f} {service['price_unit']}. "
                    f"{service['description']}"
                )
        return "That service was not found. Please give the service name."

    def request_pickup_change(self, order_id, new_date):
        """Ask staff to approve a pickup-date change; the date does not change yet.

        Args:
            order_id: The exact print order ID, like P101.
            new_date: The requested pickup date, in YYYY-MM-DD format.
        """
        order_id = order_id.upper()
        order = database.find_order(self.db_file, order_id)
        if order is None:
            return "No print order with that ID was found. Order IDs look like P100."
        if order["status"] == "cancelled":
            return "A cancelled order cannot have its pickup date changed."
        try:
            valid_date = date.fromisoformat(new_date)
        except ValueError:
            return "Please give a valid pickup date in YYYY-MM-DD format."
        if valid_date.isoformat() != new_date:
            return "Please give a valid pickup date in YYYY-MM-DD format."
        number = database.add_change_request(self.db_file, order_id, new_date)
        return (
            f"Request {number} was sent to staff. The pickup date has not changed yet."
        )

    def check_request(self, number):
        """Look up staff's decision on one pickup-date change request.

        Args:
            number: The request number, like 3.
        """
        try:
            request = database.find_request(self.db_file, int(number))
        except ValueError:
            return "Request numbers look like 3."
        except OverflowError:
            return f"There is no request {number}."
        if request is None:
            return f"There is no request {number}."
        order_id = request["order_id"]
        if request["status"] == "waiting":
            return f"Request {number} for order {order_id} is waiting for staff."
        return f"Request {number} for order {order_id} was {request['status']}."

    def run(self, name, arguments, history):
        """Check the tool name and arguments before running a request."""
        if name == "look_up_print_order":
            order_id = self.clean(arguments, "order_id")
            if order_id == "":
                return "The order ID is missing. Ask the customer for it."
            if not self.customer_said(history, order_id):
                return "The customer has not given that order ID. Ask them for it."
            return self.look_up_print_order(order_id)
        if name == "check_service":
            service = self.clean(arguments, "name")
            if service == "":
                return "The service name is missing. Ask the customer for it."
            return self.check_service(service)
        if name == "request_pickup_change":
            order_id = self.clean(arguments, "order_id")
            new_date = self.clean(arguments, "new_date")
            if order_id == "" or new_date == "":
                return "The order ID and the new pickup date are both needed."
            if not self.customer_said(history, order_id):
                return "The customer has not given that order ID. Ask them for it."
            if not self.customer_said(history, new_date):
                return "The customer has not given that date. Ask them for it."
            return self.request_pickup_change(order_id, new_date)
        if name == "check_request":
            number = self.clean(arguments, "number")
            if number == "":
                return "The request number is missing. Ask the customer for it."
            if not self.customer_said(history, number):
                return (
                    "The customer has not given that request number. Ask them for it."
                )
            return self.check_request(number)
        return f"There is no tool named {name}."

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if it is missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return text in lower case as whole words, without ?.!,# around each word."""
        cleaned = []
        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#"))
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text):
        """Return True if the customer typed text as whole words."""
        wanted = self.words(text)
        for message in history:
            if message["role"] == "user" and wanted in self.words(message["content"]):
                return True
        return False
