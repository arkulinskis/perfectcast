from anvil import *

from ._anvil_designer import EventLineTemplate
from ... import pc, router


class EventLine(EventLineTemplate):
    """A creator's cast vote in a list: title, who opened it, when it closes in the reader's time zone."""

    def __init__(self, **properties):
        super().__init__(**properties)
        e, n = self.item, self.dom_nodes
        pc.link(n["link"], router.href("event", e["key"]))
        n["title"].textContent = e["title"]
        n["line"].textContent = "%s%s. %s %s" % ("An example. " if e.get("demo") else "", "Opened by " + e["creator"], "Closes" if e["open"] else "The result is in. Closed",
                                                 pc.window.PCX.when(e["closes"]))
