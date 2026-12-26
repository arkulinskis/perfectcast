import anvil.js
from anvil import *

from ._anvil_designer import BallotCharTemplate
from ... import pc, state


class BallotChar(BallotCharTemplate):
    """One character of a new vote: on or off, moods or actors, and the choices. Edits go straight into item."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.on_box.text = "%s (%s)" % (self.item["name"], self.item["role_label"].lower())
        self.on_box.checked = self.item["_on"]
        self.names_box.text = self.item["_names"]
        self.dom_nodes["looks"].addEventListener("click", anvil.js.report_exceptions(self._drop))
        self._draw()

    def _draw(self):
        x, n = self.item, self.dom_nodes
        pc.show(n["inside"], x["_on"])
        mood = x["_kind"] == "mood"
        for el, on in ((self.kind_mood, mood), (self.kind_stars, not mood)):
            el.classes["on"] = on
            state.set_attr(el, "aria-pressed", "true" if on else "false")
        pc.show(n["moods"], mood)
        pc.show(n["names"], not mood)
        n["looks"].innerHTML = "".join('<button type="button" data-i="%d" aria-label="Leave out: %s"><span class="pcx-q-pic">%s</span><span>%s</span><span class="pcx-x"><i class="ic ic-x" aria-hidden="true"></i></span></button>' % (
            i, pc.esc(o["label"]), pc.window.PCX.look(pc.js(o["look"])), pc.esc(o["label"])) for i, o in enumerate(x["_looks"])) or '<p class="muted small">No moods yet. Add at least two.</p>'
        self.add_button.enabled = len(x["_looks"]) < x["_max"]

    def _drop(self, event):
        b = event.target.closest("button[data-i]")
        if b:
            self.item["_looks"].pop(int(b.getAttribute("data-i")))
            self._draw()

    def kind_click(self, event):
        self.item["_kind"] = event.currentTarget.getAttribute("data-kind")
        self._draw()

    def read(self):
        """The row as it stands (asked when saving: a tick made just before may not have raised its event yet)."""
        self.item.update(_on=bool(self.on_box.checked), _names=self.names_box.text or "")
        return self.item

    @handle("on_box", "change")
    def on_box_change(self, **event_args):
        self.item["_on"] = bool(self.on_box.checked)
        self._draw()

    @handle("names_box", "change")
    def names_box_change(self, **event_args):
        self.item["_names"] = self.names_box.text or ""

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        from ...Dialogs.ScenePick import ScenePick
        got = alert(ScenePick(options=self.item["_options"]), buttons=[], role="app-dialog")
        if not got:
            return
        if any(o["label"] == got["label"] for o in self.item["_looks"]):
            state.toast("That mood is on the ballot already.")
            return
        self.item["_looks"].append(got)
        self._draw()
