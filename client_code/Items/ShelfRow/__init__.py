from anvil import *

from ._anvil_designer import ShelfRowTemplate
from ... import pc, router


class ShelfRow(ShelfRowTemplate):
    """A book on my private reading shelf: want to read, chapter N, or finished."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r, n = self.item, self.dom_nodes
        n["title"].textContent = r["book"]["title"]
        pc.link(n["title"], router.href("book", r["book"]["key"]))
        n["place"].textContent = "finished" if r["finished"] else "chapter %d" % r["chapter"] if r["chapter"] else "want to read"
