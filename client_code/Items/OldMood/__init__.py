from anvil import *

from ._anvil_designer import OldMoodTemplate
from ... import pc


class OldMood(OldMoodTemplate):
    """An older version of a mood, marked "before chapter N". Its votes don't count any more."""

    def __init__(self, **properties):
        super().__init__(**properties)
        v, n = self.item, self.dom_nodes
        self.look.look = v["look"]
        n["mark"].textContent = "Before chapter %d" % v["chapter"]
        n["line"].textContent = v["line"]
        n["words"].textContent = v.get("words") or ("The words are kept back until you've read that far." if v.get("hidden") else "")
        pc.show(n["words"], bool(n["words"].textContent))
