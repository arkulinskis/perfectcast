import anvil.js
from anvil import *

from ._anvil_designer import ModItemTemplate
from ... import pc, state


class ModItem(ModItemTemplate):
    """One thing to decide in the moderators' queue. A tap on an action decides it and raises x-decided."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["title"].textContent = x["title"]
        n["text"].textContent = x["text"]
        n["why"].textContent = x.get("why") or ""
        n["by"].textContent = "From %s, %s." % (x["by"], state.ago(x["created"]))
        pc.show(n["link"], bool(x.get("link")))
        if x.get("link"):
            pc.link(n["link"], x["link"])
        n["where"].textContent = x.get("where") or ""
        n["actions"].innerHTML = ('<button type="button" class="ui-btn sm" data-a="hear"><i class="ic ic-volume"></i>Listen</button>' if x.get("sound") else "") + "".join(
            '<button type="button" class="ui-btn sm %s" data-a="%s">%s</button>' % (style, a, pc.esc(label)) for a, label, style in x["actions"])
        n["actions"].addEventListener("click", anvil.js.report_exceptions(self._tap))

    def _tap(self, event):
        b = event.target.closest("button[data-a]")
        if not b:
            return
        a = b.getAttribute("data-a")
        if a == "hear":
            r = state.call("voice_audio", self.item["sound"])
            if r:
                pc.window.PCX.play(r["sound"], None)
            return
        for other in pc.loose(self.dom_nodes["actions"].querySelectorAll("button")):
            other.disabled = True
        r = state.call("mod_decide", self.item["type"], self.item["id"], a)
        if r:
            state.toast(r["message"], "ok")
        self.parent.raise_event("x-decided")
