import anvil.js
from anvil import *

from ._anvil_designer import StageTemplate
from ... import pc


class Stage(StageTemplate):
    """The 3D scene (theme/assets/pcx-stage.js). It starts when the page shows and is taken down when it's left.
    Without WebGL the same scene stays as a drawing. A tap raises x-part with the part that was tapped."""

    def __init__(self, **properties):
        self._look, self._ctl = None, pc.loose(None)
        super().__init__(**properties)

    @property
    def look(self):
        return self._look

    @look.setter
    def look(self, value):
        self._look = value
        if self._ctl is not None and value:
            self._ctl.set(pc.js(value))

    @handle("", "show")
    def form_show(self, **event_args):
        stage = getattr(pc.window, "PCXS", None)
        if self._ctl is None and stage and self._look:
            self._ctl = stage.mount(self.dom_nodes["stage"], pc.js(self._look),
                                    {"onPick": anvil.js.report_exceptions(lambda part: self.raise_event("x-part", part=part))})

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._ctl is not None:
            self._ctl.dispose()
            self._ctl = None
