import anvil.js
import anvil.server
from anvil import *

from ._anvil_designer import VoicesTemplate
from ... import pc, router, state


class Voices(VoicesTemplate):
    """#voices/<characterKey>: how fans hear a character. In words (from their moods), and short lines members read in
    their own voice. Recording happens in the browser; nothing leaves it before "Send my reading"."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self.take, self.recording = pc.loose(None), False
        self.voices_panel.add_event_handler("x-changed", self._changed)
        d = self._load()
        if not d:
            return
        n = self.dom_nodes
        self.line_box.items = [(x, x) for x in d["lines"]] + [("My own words", "")]
        self.voice = {}
        for part, label in (("accent", "Accent"), ("pitch", "Pitch"), ("tone", "Tone")):
            pick = getattr(self, part + "_pick")
            pick.fill(part, d["options"][part], label, empty=True)
            pick.add_event_handler("x-pick", self._picked)
        n["max"].textContent = str(d["max_seconds"])
        state.set_control_attr(self.own_box, "maxlength", 140)
        if not pc.window.PCX.canRecord():
            self.rec_button.enabled = False
            n["status"].textContent = "This browser can't record. You can still listen and vote."
        self._line()

    def _load(self):
        self.d = d = anvil.server.call("get_voices", self.key)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "That character isn't here."
            return None
        ch, fans = d["character"], d["fans"]
        self.title = "The voice of " + ch["name"]
        n["title"].textContent = "How does %s sound?" % ch["name"]
        n["back"].textContent = "%s, %s" % (ch["name"], d["book"]["title"])
        pc.link(n["back"], router.href("character", ch["key"]))
        n["fans"].textContent = fans["voice"] if fans["voice"] else "Nobody has described the voice yet"
        self.voices_panel.items = d["readings"]
        pc.show(n["none"], not d["readings"])
        return d

    def _changed(self, **event_args):
        self._load()

    def _picked(self, **event_args):
        self.voice[event_args["part"]] = event_args["value"]

    def _words(self):
        return (self.line_box.selected_value or self.own_box.text or "").strip()

    @handle("line_box", "change")
    def line_box_change(self, **event_args):
        self._line()

    @handle("own_box", "change")
    def own_box_change(self, **event_args):
        self._line()

    def _line(self):
        pc.show(self.dom_nodes["own_field"], not self.line_box.selected_value)
        self.dom_nodes["say"].textContent = self._words()

    @handle("rec_button", "click")
    def rec_button_click(self, **event_args):
        if self.recording:
            self._stop()
            return
        if not pc.need_sign_in("Sign up to read a line."):
            return
        if len(self._words()) < 4:
            state.toast("Write the line first.", "error")
            return
        n = self.dom_nodes
        try:
            pc.window.PCX.recStart(self.d["max_seconds"], anvil.js.report_exceptions(self._stop))
        except Exception:
            n["status"].textContent = "The microphone didn't start. Allow it for this page in your browser, then try again."
            return
        self.recording = True
        self.rec_button.text = "Stop"
        self.hear_button.visible = False
        n["status"].textContent = "Recording. Read the line, then press Stop."

    def _stop(self, *args):
        if not self.recording:
            return
        self.recording = False
        self.take = pc.window.PCX.recStop()
        self.rec_button.text = "Record it again"
        ok = bool(self.take)
        self.hear_button.visible = ok
        pc.show(self.dom_nodes["send"], ok)
        self.dom_nodes["status"].textContent = "%s recorded. Listen to it before you send it." % state.plural(self.take["seconds"], "second") if ok else "Nothing was recorded."

    @handle("hear_button", "click")
    def hear_button_click(self, **event_args):
        if self.take:
            pc.window.PCX.play(self.take["sound"], None)

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        if not self.take:
            return
        self.send_button.enabled = False
        try:
            r = pc.ask("add_recording", self.key, self.take["sound"], self.take["seconds"], self._words(), self.voice, bool(self.own_tick.checked), bool(self.adult_tick.checked))
        finally:
            self.send_button.enabled = True
        if r and r.get("kind"):
            pc.stopped(r, self._words(), can_ask=False)
        elif r:
            state.toast(r["message"], "ok")
            self.take = None
            pc.show(self.dom_nodes["send"], False)
            self.hear_button.visible = False
            self.dom_nodes["status"].textContent = r["message"]
            self._load()

    @handle("", "hide")
    def form_hide(self, **event_args):
        pc.window.PCX.hush()
        pc.window.PCX.recCancel()
