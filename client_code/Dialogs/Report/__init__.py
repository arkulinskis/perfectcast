from anvil import *

from ._anvil_designer import ReportTemplate
from ... import state


class Report(ReportTemplate):
    """Flag a collage, a comment, a mood, a reading or an event for the admins (report). Closes with True when sent."""

    def __init__(self, kind="casting", target="", **properties):
        super().__init__(**properties)
        self._kind, self._target = kind, target
        names = {"comment": "comment", "mood": "cast", "recording": "recording", "event": "event"}
        self.dom_nodes["title"].textContent = "Report this " + names.get(kind, "collage")
        self.r_explicit.visible = self.r_privacy.visible = kind in ("casting", "comment")
        self.r_link.visible = kind == "event"
        self.r_pretend.visible = kind in ("event", "recording")
        state.set_control_attr(self.note_box, "maxlength", 400)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        reason = "rude"
        for rb in (self.r_rude, self.r_spam, self.r_explicit, self.r_privacy, self.r_link, self.r_pretend, self.r_other):
            if rb.selected:
                reason = rb.value
        self.send_button.enabled = False
        try:
            r = state.call("report", self._kind, self._target, reason, self.note_box.text or "")
        finally:
            self.send_button.enabled = True
        if r:
            state.toast(r.get("message") or "Thank you.", "ok")
            self.raise_event("x-close-alert", value=True)
