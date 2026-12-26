from anvil import *

from ._anvil_designer import LookTemplate
from ... import pc


class Look(LookTemplate):
    """A mood drawn as a picture (PCX.draw): the still version of the 3D stage. alt = the scene in words."""

    def __init__(self, **properties):
        self._look, self._alt, self._ready = None, "", False
        super().__init__(**properties)
        self._ready = True
        self._draw()

    def _draw(self):
        if self._ready and self._look and getattr(pc.window, "PCX", None):
            pc.window.PCX.draw(self.dom_nodes["art"], pc.js(self._look), pc.js({"alt": self._alt}))

    @property
    def look(self):
        return self._look

    @look.setter
    def look(self, value):
        self._look = value
        self._draw()

    @property
    def alt(self):
        return self._alt

    @alt.setter
    def alt(self, value):
        self._alt = value or ""
        self._draw()
