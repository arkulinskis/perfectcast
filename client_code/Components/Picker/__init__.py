import anvil.js
from anvil import *

from ._anvil_designer import PickerTemplate
from ... import pc, state


class Picker(PickerTemplate):
    """One row of choices (coat, weather, hair ...). Drawn as one piece, so a page with twenty rows stays quick."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._part, self._options, self._most, self._value, self._empty = "", [], 1, pc.loose(None), False
        self.dom_nodes["row"].addEventListener("click", anvil.js.report_exceptions(self._click))

    def fill(self, part, options, label, most=1, empty=False, swatches=False):
        """options: [[key, label]]. most > 1: up to that many. empty: tapping the chosen one clears it."""
        self._part, self._options, self._most, self._empty = part, options, most, empty
        n = self.dom_nodes
        n["label"].textContent = label
        n["group"].setAttribute("aria-label", label)
        n["row"].innerHTML = "".join('<button type="button" class="%s" data-v="%s" %s>%s%s</button>' % (
            "sw" if swatches else "", k, 'aria-label="%s" title="%s"' % (text, text) if swatches else "",
            pc.window.PCX.icon(part, k), "" if swatches else pc.esc(text)) for k, text in options)
        self._draw()

    def _draw(self):
        chosen = self._value if isinstance(self._value, list) else [self._value]
        for b in pc.loose(self.dom_nodes["row"].querySelectorAll("button")):
            on = b.getAttribute("data-v") in chosen
            b.classList.toggle("on", on)
            b.setAttribute("aria-pressed", "true" if on else "false")

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, value):
        self._value = value
        self._draw()

    def step(self):
        """The next choice (a tap on that part of the scene)."""
        keys = [o[0] for o in self._options]
        i = keys.index(self._value) if self._value in keys else -1
        self._set(keys[(i + 1) % len(keys)])

    def _set(self, value):
        self.value = value
        self.raise_event("x-pick", part=self._part, value=value)

    def _click(self, event):
        b = event.target.closest("button")
        if not b:
            return
        v = b.getAttribute("data-v")
        if self._most > 1:
            now = list(self._value or [])
            if v in now:
                now.remove(v)
            elif len(now) < self._most:
                now.append(v)
            else:
                state.toast("Up to %d. Tap one of them again to let it go." % self._most)
                return
            self._set(now)
        else:
            self._set(None if self._empty and v == self._value else v)
