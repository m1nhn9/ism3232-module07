# Author: Minh Nguyen
"""Lookup-only fallback for Campus Print Desk."""


class KeywordModel:
    """Use simple keywords when the real model is unavailable."""

    def decide(self, instructions, history, tools):
        """Return a lookup request or a fixed text reply."""
        last = history[-1]
        if last["role"] == "tool":
            return {"text": last["content"]}
        text = last["content"].lower()
        if any(word in text for word in ["change", "move", "reschedule"]):
            return {
                "text": "Please contact print-desk staff for pickup-date changes in keyword mode."
            }
        if "request" in text:
            return {
                "text": "Please ask print-desk staff to check the request in keyword mode."
            }
        if "order" in text:
            return {
                "tool": "look_up_print_order",
                "arguments": {"order_id": last["content"]},
            }
        if any(
            word in text for word in ["printing", "binding", "lamination", "service"]
        ):
            return {"tool": "check_service", "arguments": {"name": last["content"]}}
        if "hello" in text:
            return {"text": "Hello! I can check a print order or a service price."}
        return {
            "text": "I'm not sure. I can check a print order or a service price, or you can ask print-desk staff."
        }
