from anvil import *

from ._anvil_designer import KindnessTemplate
from ... import pc


class Kindness(KindnessTemplate):
    """The kindness check stopped some words: what was found, a tip, and the way to a moderator.
    Closes with "ask" (send it to a moderator) or None (change the words)."""

    def __init__(self, hit=None, text="", can_ask=True, **properties):
        super().__init__(**properties)
        hit, n = hit or {}, self.dom_nodes
        n["message"].textContent = hit.get("message") or ""
        n["tip"].textContent = hit.get("tip") or ""
        words = hit.get("words") or ""
        body = pc.esc(text)
        at = text.lower().find(words.lower()) if words else -1
        if at >= 0:
            body = pc.esc(text[:at]) + "<mark>" + pc.esc(text[at:at + len(words)]) + "</mark>" + pc.esc(text[at + len(words):])
        n["text"].innerHTML = body
        self.ask_button.visible = can_ask
        pc.show(n["ask_note"], can_ask)

    @handle("ask_button", "click")
    def ask_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="ask")

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
