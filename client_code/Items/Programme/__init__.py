from anvil import *

from ._anvil_designer import ProgrammeTemplate
from ... import pc, router, state


class Programme(ProgrammeTemplate):
    """One line of the cast list on a book page, set like a theatre programme: the character, dots, who the fans see.
    item = a character from get_book + "_live", "_mine" (my collage's key) and "_mood" (my mood's key)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        c, n = self.item, self.dom_nodes
        top, mood = (c.get("top") or [None])[0], c["mood"]
        href = router.href("character", c["key"])
        for node in (n["pic"], n["name"], n["count"]):
            pc.link(node, href)
        n["pic"].setAttribute("aria-label", c["name"])
        n["name"].textContent = c["name"]
        n["star"].textContent = top["name"] if top else "not named yet"
        n["star"].classList.toggle("none", not top)
        if top:
            n["star"].setAttribute("title", "%d%% of the fans who named an actor" % top["pct"])
        n["role"].textContent = c["role_label"] + (". " + c["blurb"] if c.get("blurb") else "")
        if mood["look"]:
            self.look.look = mood["look"]
        elif top and top.get("photo"):
            n["img"].setAttribute("src", pc.photo(top["photo"], True))
            pc.show(n["img"], True)
        else:
            n["mono"].textContent = state.initials(c["name"])
            pc.show(n["mono"], True)
        n["line"].textContent = mood["line"] if mood["n"] else "Nobody has given them a mood yet"
        off = c.get("official")
        pc.show(n["studio"], bool(off))
        if off:
            n["studio"].textContent = "Studio cast: %s%s" % (off["name"], (", and the fans agree" if off.get("agree") else ", the fans' number %d" % off["rank"] if off.get("rank") else ", not a fan pick") if top else "")
        a = c.get("author")
        pc.show(n["author"], bool(a))
        if a:
            n["author"].innerHTML = '<a href="%s">How the author pictures them</a>' % router.href("look", a["key"])
        total = mood["n"] + (c.get("casts") or 0)
        n["count"].textContent = state.plural(total, "cast") if total else "Be the first"
        self.cast_button.visible = bool(c.get("_live"))
        self.cast_button.text = "Change yours" if c.get("_mood") else "Cast"
        self.cast_button.role = ["btn", "btn-sm", "ic-edit" if c.get("_mood") else "ic-sparkle"]

    @handle("cast_button", "click")
    def cast_button_click(self, **event_args):
        router.go("mood", self.item["key"])
