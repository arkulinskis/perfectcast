import anvil.js
from anvil import *

from ._anvil_designer import CropTemplate
from ... import pc, state


class Crop(CropTemplate):
    """Frame a picked picture (PC.mountCrop: drag, pinch, wheel, zoom slider, arrow keys), then shrink it on the device.
    Closes with {full, thumb, bytes, label, rights} (JPEG data URLs) or None. rights = whose picture it is: optional while
    the site works "as today", needed once an admin has switched to rights-safe uploads (safe=True)."""

    def __init__(self, file=None, kind="portrait", label="", safe=False, **properties):
        super().__init__(**properties)
        self._file, self._kind, self._ctl = file, kind, pc.loose(None)
        shape = "600×900" if kind == "cover" else "600×750"
        self.dom_nodes["title"].textContent = "Frame the cover" if kind == "cover" else "Frame the photo"
        self.dom_nodes["hint"].textContent = ("Drag to move, zoom with the slider. We save a small %s picture, so your "
                                              "drawer stays light." % shape)
        if kind == "cover":
            self.dom_nodes["frame"].classList.add("cover")
        self.name_field.visible = kind != "cover"
        self.name_box.text = label or ""
        state.set_control_attr(self.name_box, "maxlength", 60)
        n = self.dom_nodes
        pc.show(n["r_skip_row"], not safe)
        n["r_skip"].checked = not safe
        for name in ("r_own", "r_licensed", "r_skip"):
            n[name].addEventListener("change", anvil.js.report_exceptions(self._whose))
        state.set_control_attr(self.source_box, "maxlength", 300)
        state.set_control_attr(self.licence_box, "maxlength", 120)

    @handle("", "show")
    def form_show(self, **event_args):
        if self._ctl is not None:
            return
        try:
            self._ctl = pc.window.PC.mountCrop(self.dom_nodes["frame"], self.dom_nodes["zoom"], self._file, self._kind)
        except Exception as e:
            self.message.text, self.message.visible = str(getattr(e, "message", "") or e), True
            return
        self.use_button.enabled = True

    def _whose(self, event):
        pc.show(self.dom_nodes["more"], self.dom_nodes["r_licensed"].checked)

    def _rights(self):
        """{kind, source, licence, confirmed}, None (not said), or False (something is missing: the message says what)."""
        n = self.dom_nodes
        if n["r_own"].checked:
            return {"kind": "own", "source": "", "licence": "", "confirmed": True}
        if n["r_licensed"].checked:
            source, licence = (self.source_box.text or "").strip(), (self.licence_box.text or "").strip()
            if len(source) < 3 or len(licence) < 2:
                self.message.text, self.message.visible = "Please say where the picture is from, and under which licence.", True
                return False
            return {"kind": "licensed", "source": source, "licence": licence, "confirmed": True}
        if n["r_skip"].checked:
            return None
        self.message.text, self.message.visible = "Please say whose picture it is. No picture at hand? A name alone is fine, or cast a mood.", True
        return False

    def _done(self, value):
        if self._ctl is not None:
            self._ctl.destroy()
        self.raise_event("x-close-alert", value=value)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self._done(None)

    @handle("use_button", "click")
    def use_button_click(self, **event_args):
        rights = self._rights()
        if rights is False:
            return
        r = self._ctl.result()
        self._done({"full": r.full, "thumb": r.thumb, "bytes": r.bytes, "label": (self.name_box.text or "").strip(), "rights": rights})
