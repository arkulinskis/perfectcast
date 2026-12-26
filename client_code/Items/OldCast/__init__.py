from anvil import *

from ._anvil_designer import OldCastTemplate


class OldCast(OldCastTemplate):
    """An older version of a collage, marked "before chapter N": the names, and the words when the reader is far enough."""

    def __init__(self, **properties):
        super().__init__(**properties)
        v, n = self.item, self.dom_nodes
        n["mark"].textContent = "Before chapter %d" % v["chapter"]
        n["names"].textContent = ", ".join(p["name"] for p in v["picks"])
        n["note"].textContent = "The words are kept back until you've read that far." if v.get("hidden") else v.get("caption") or ""
