import anvil.js
from anvil import *

from ._anvil_designer import VoiceLineTemplate
from ... import pc, router, state


class VoiceLine(VoiceLineTemplate):
    """One member's own reading: play, "That's them" (one vote per member and character), delete, report."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r, n = self.item, self.dom_nodes
        user = r.get("user") or {}
        n["line"].textContent = r["line"]
        n["who"].textContent = user.get("name") or "A fan"
        if user.get("id"):
            pc.link(n["who"], router.href("fan", user["id"]))
        n["how"].textContent = " · ".join([x for x in (r["voice"], "%d seconds" % r["seconds"], state.plural(r["votes"], "vote")) if x])
        live = r["status"] == "live"
        pc.show(n["wait"], not live)
        self.vote_button.visible = live and not r["mine"]
        self.vote_button.text = "You picked this" if r["voted"] else "That's them"
        self.vote_button.role = ["btn", "btn-sm", "btn-soft" if r["voted"] else "", "ic-check" if r["voted"] else "ic-heart"]
        state.set_control_attr(self.vote_button, "aria-pressed", "true" if r["voted"] else "false")
        self.delete_button.visible = bool(r["can_delete"])
        self.report_button.visible = live and not r["mine"]
        self._on = False

    def play_click(self, event):
        if self._on:
            pc.window.PCX.hush()
            self._stopped()
            return
        r = state.call("voice_audio", self.item["key"])
        if r:
            try:
                pc.window.PCX.play(r["sound"], anvil.js.report_exceptions(self._stopped))
            except Exception:
                state.toast("This browser can't play that recording.", "error")
                return
            self._on = True
            self.dom_nodes["play_text"].textContent = "Stop"

    def _stopped(self, *args):
        self._on = False
        self.dom_nodes["play_text"].textContent = "Play"

    @handle("vote_button", "click")
    def vote_button_click(self, **event_args):
        if pc.need_sign_in("Sign up to vote for a voice.") and state.call("vote_voice", self.item["key"]):
            self.parent.raise_event("x-changed")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The recording is erased. This can't be undone.", title="Delete this recording?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_recording", self.item["key"]) is not None:
                state.toast("Recording deleted")
                self.parent.raise_event("x-changed")

    @handle("report_button", "click")
    def report_button_click(self, **event_args):
        if pc.need_sign_in("Sign in to report something to the admins."):
            from ...Dialogs.Report import Report
            alert(Report(kind="recording", target=self.item["key"]), buttons=[], role="app-dialog")
