from anvil import *

from ._anvil_designer import AuthorRowTemplate
from ... import pc, router, state


class AuthorRow(AuthorRowTemplate):
    """An author's invitation in the admin page. The mark is given and taken away by hand."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i, n = self.item, self.dom_nodes
        n["title"].textContent = "%s, %s" % (i["name"], i["book"])
        n["line"].textContent = ("Cancelled." if i["revoked"] else "Has the Author mark: %s (%s)." % (i["who"], i["email"]) if i["verified"] else
                                 "Accepted by %s (%s), %s. Check that it's really them before you give the mark." % (i["who"], i["email"], state.ago(i["used"])) if i["used"] else
                                 "Waiting. Send them the link.") + (" An example." if i["demo"] else "")
        self.copy_button.visible = not i["revoked"] and not i["used"]
        self.mark_button.visible = bool(i["used"]) and not i["revoked"]
        self.mark_button.text = "Take the mark away" if i["verified"] else "Give the Author mark"
        self.revoke_button.visible = not i["revoked"]

    def _do(self, action):
        if state.call("admin_author_mark", self.item["key"], action):
            state.toast("Done", "ok")
            self.parent.raise_event("x-changed")

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        pc.share(router.href("author", self.item["key"]), "An invitation to cast your characters")

    @handle("mark_button", "click")
    def mark_button_click(self, **event_args):
        if self.item["verified"]:
            self._do("unverify")
        elif confirm("Readers will see \"Author\" beside everything this account casts for the book. Have you checked who they are?", title="Give the Author mark?",
                     buttons=[("Not yet", False), ("Yes, I checked", True)], role="app-dialog"):
            self._do("verify")

    @handle("revoke_button", "click")
    def revoke_button_click(self, **event_args):
        if confirm("The link stops working and the mark goes away. Their casts stay as ordinary ones.", title="Cancel this invitation?",
                   buttons=[("Keep it", False), ("Cancel it", True)], role="app-dialog"):
            self._do("revoke")
