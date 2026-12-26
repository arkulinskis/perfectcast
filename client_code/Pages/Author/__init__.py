import anvil.server
from anvil import *

from ._anvil_designer import AuthorTemplate
from ... import pc, router, state


class Author(AuthorTemplate):
    """#author/<invitation>: an author's private invitation to cast their own characters. An admin makes the link and
    gives the Author mark by hand; accepting the invitation alone changes nothing that others see."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self._load()

    def _load(self):
        d = anvil.server.call("get_invite", self.key)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "This invitation isn't valid."
            return
        b = d["book"]
        n["title"].textContent = "How do you picture them, %s?" % d["name"]
        n["hello"].innerHTML = 'Your readers are casting <a href="%s">%s</a>. We\'d love to show how you see your characters yourself.' % (router.href("book", b["key"]), pc.esc(b["title"]))
        n["status"].textContent = ("You have the Author mark. Your casts show it." if d["verified"] else
                                   "Thank you! We'll check that it's you, then add the mark. You can start casting already: until then it looks like any other cast." if d["accepted"] else
                                   "Accept with the account you want to cast with.")
        self.accept_button.visible = not d["accepted"]
        pc.show(n["chars_box"], d["accepted"])
        self.chars_panel.items = [{"href": router.href("mood", c["key"]), "label": c["name"], "icon": "sparkle"} for c in d["characters"]]

    @handle("accept_button", "click")
    def accept_button_click(self, **event_args):
        if pc.need_sign_in("Sign up or sign in, then accept. This link stays open.") and state.call("accept_invite", self.key):
            self._load()
