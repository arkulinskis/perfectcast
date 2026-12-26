import anvil.server
from anvil import *

from ._anvil_designer import RulesTemplate
from ... import pc, router, state


class Rules(RulesTemplate):
    """#rules: the house rules in plain words and the takedown form (no account needed).
    #rules/<key>: the private page of one request, with the answer once a moderator has decided."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        n = self.dom_nodes
        d = anvil.server.call("get_rules")
        n["mode"].textContent = ("Right now, saying where a picture is from is up to you." if d["photo_mode"] == "today" else
                                 "New uploads need the source and the licence, or your word that the picture is your own.")
        self.kind_box.items = [(v, k) for k, v in d["kinds"]]
        self.relation_box.items = [(v, k) for k, v in d["relations"]]
        for box, limit in ((self.target_box, 300), (self.statement_box, 1000), (self.name_box, 80), (self.email_box, 120)):
            state.set_control_attr(box, "maxlength", limit)
        state.set_control_attr(self.email_box, "autocomplete", "email")
        state.set_control_attr(self.name_box, "autocomplete", "name")
        if args and args[0] == "takedown":
            pc.window.setTimeout(lambda: pc.window.PCX.reveal(n["form_h"]), 300)
        elif args:
            self._show_answer(args[0])

    def _show_answer(self, key):
        n = self.dom_nodes
        r = state.call("takedown_status", key)
        if not r:
            return
        pc.show(n["answer"], True)
        is_open = r["status"] == "open"
        n["answer_h"].textContent = "We have your request" if is_open else "Our answer"
        n["answer_p"].textContent = ("Sent %s. A moderator will read it. Come back to this page for the answer." % state.ago(r["created"])) if is_open else r["answer"]

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        self.send_button.enabled = False
        try:
            r = state.call("request_takedown", self.kind_box.selected_value, self.target_box.text or "", self.relation_box.selected_value, self.name_box.text or "",
                           self.email_box.text or "", self.statement_box.text or "", bool(self.true_box.checked))
        finally:
            self.send_button.enabled = True
        if r:
            state.toast("Thank you. We have your request.", "ok")
            router.go("rules", r["key"])
