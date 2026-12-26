from anvil import *

from ._anvil_designer import PlaceTemplate
from ... import pc, state


class Place(PlaceTemplate):
    """My chapter in this book (Reading.set_reading). Private; the words of later chapters are never sent to me."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._book: str = ""

    def fill(self, book_key, reading):
        self._book = book_key
        self._draw(reading)

    def _draw(self, r):
        n = self.dom_nodes
        done = bool(r.get("finished"))
        n["now"].textContent = ("You've finished this book: nothing is hidden from you." if done else
                                "You've read up to chapter %d." % r["chapter"] if r.get("chapter") else
                                "How far have you read? We hide what comes later.")
        n["chapter"].value = "" if done or not r.get("chapter") else str(r["chapter"])
        self.done_button.text = "I'm still reading" if done else "I've finished it"
        self._done = done

    def _save(self, chapter, finished):
        if not pc.need_sign_in("Sign up to keep your place in the book."):
            return
        r = state.call("set_reading", self._book, chapter, finished)
        if r:
            self._draw(r["reading"])
            self.raise_event("x-moved", reading=r["reading"])

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self._save(self.dom_nodes["chapter"].value or 0, False)

    @handle("done_button", "click")
    def done_button_click(self, **event_args):
        self._save(self.dom_nodes["chapter"].value or 0, not self._done)
