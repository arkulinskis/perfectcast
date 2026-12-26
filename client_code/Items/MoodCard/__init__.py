from anvil import *

from ._anvil_designer import MoodCardTemplate
from ... import pc, router, state


class MoodCard(MoodCardTemplate):
    """One fan's mood. item = a card from Moods.card; item["_for"] shows which character it is (My casts, a fan's page)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        m, n = self.item, self.dom_nodes
        user = m.get("user") or {}
        pc.link(n["open"], router.href("look", m["key"]))
        n["open"].setAttribute("aria-label", "%s, cast by %s" % (m["character"]["name"], user.get("name") or "a fan"))
        self.look.look = m["look"]
        pc.show(n["author"], bool(m.get("author")))
        pc.show(n["for_line"], bool(m.get("_for")))
        if m.get("_for"):
            n["for_line"].innerHTML = '<a href="%s">%s</a> in %s' % (router.href("character", m["character"]["key"]), pc.esc(m["character"]["name"]), pc.esc(m["book"]["title"]))
        n["line"].textContent = m["line"]
        words = m.get("words") or ("Words from after chapter %d are kept back." % m["chapter"] if m.get("words_hidden") else "")
        n["words"].textContent = words
        n["words"].classList.toggle("muted", not m.get("words"))
        pc.show(n["words"], bool(words))
        n["who"].textContent = user.get("name") or "A fan"
        if user.get("id"):
            pc.link(n["who"], router.href("fan", user["id"]))
        else:
            n["who"].removeAttribute("href")
        n["ago"].textContent = state.ago(m.get("updated")) + (" · after chapter %d" % m["chapter"] if m.get("chapter") else "")
        pc.show(n["hidden_badge"], bool(m.get("hidden")))
