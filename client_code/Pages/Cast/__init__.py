import anvil.js
import anvil.server
from anvil import *

from ._anvil_designer import CastTemplate
from ... import pc, router, state


class Cast(CastTemplate):
    """#cast/<key>: one collage, big. The stars with their "why", swoon, save as image, share, comments, report;
    edit / delete for its owner (and admins). More collages of the same character below."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self.comments_panel.add_event_handler("x-delete", self._delete_comment)
        self.comments_panel.add_event_handler("x-report", self._report_comment)
        self.place.add_event_handler("x-moved", self._moved)
        state.set_control_attr(self.comment_box, "maxlength", 500)
        state.set_control_attr(self.comment_box, "aria-label", "Your comment")
        self.dom_nodes["chapter"].addEventListener("input", anvil.js.report_exceptions(self._note))
        self._load()

    def _moved(self, **event_args):
        self._load()

    def _load(self):
        d = anvil.server.call("get_cast", self.key)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "That collage is gone."
            return
        self.d = d
        c, ch = d["cast"], d["cast"]["character"]
        user = c.get("user") or {}
        self.title = "%s's %s" % (user.get("name") or "A fan", ch["name"])
        self.collage.cast = c
        pc.show(n["hidden_note"], bool(c.get("hidden")))
        n["for_link"].textContent = "%s · %s" % (ch.get("role_label") or "", (c.get("book") or {}).get("title") or "")
        pc.link(n["for_link"], router.href("character", ch["key"]))
        n["name"].textContent = ch["name"]
        n["avatar"].textContent = state.initials(user.get("name"))
        n["user_link"].textContent = user.get("name") or "a fan"
        if user.get("id"):
            pc.link(n["user_link"], router.href("fan", user["id"]))
        else:
            n["user_link"].removeAttribute("href")
        n["ago"].textContent = state.ago(c.get("updated"))
        n["caption"].textContent = c.get("caption") or ""
        pc.show(n["caption"], bool(c.get("caption")))
        self.heart.cast = c
        pc.show(n["edit_link"], bool(c.get("mine")))
        pc.link(n["edit_link"], router.href("castedit", ch["key"]))
        self.delete_button.visible = bool(c.get("can_delete"))
        self.report_button.visible = not c.get("mine")
        picks = []
        for i, p in enumerate(c.get("picks") or []):
            p = dict(p)
            p["_lead"] = i == 0 and len(c["picks"]) > 1
            picks.append(p)
        self.stars_panel.items = picks
        self.add_part.visible = bool(state.me())
        pc.show(n["join"], not state.me())
        self.place.fill(c["book"]["key"], d["reading"])
        pc.show(n["shield"], bool(c.get("shield")))
        n["shield"].textContent = "The words were written after chapter %d. Tell us below how far you've read to see them." % c["chapter"] if c.get("shield") else ""
        if any(x["shield"] == "chapter" for x in d["comments"]) or c.get("shield"):
            pc.loose(n["place_box"]).open = True
        pc.show(n["older"], bool(d.get("versions")))
        self.older_panel.items = d.get("versions") or []
        self._draw_comments()
        pc.show(n["more"], bool(d.get("more")))
        n["more_title"].textContent = "More %s collages" % ch["name"]
        pc.link(n["more_link"], router.href("character", ch["key"]))
        more = []
        for x in d.get("more") or []:
            x = dict(x)
            x["_no_for"] = True
            more.append(x)
        self.more_panel.items = more

    def _draw_comments(self):
        cs = self.d["comments"]
        self.comments_panel.items = cs
        pc.show(self.dom_nodes["no_comments"], not cs)
        self.dom_nodes["ccount"].textContent = "(%d)" % len(cs) if cs else ""

    def _delete_comment(self, **event_args):
        x = event_args["comment"]
        if confirm("This can't be undone.", title="Delete this comment?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_comment", x["id"]) is not None:
                self.d["comments"] = [y for y in self.d["comments"] if y["id"] != x["id"]]
                self._draw_comments()

    def _report_comment(self, **event_args):
        if pc.need_sign_in("Sign in to report something to the admins."):
            from ...Dialogs.Report import Report
            alert(Report(kind="comment", target=event_args["comment"]["id"]), buttons=[], role="app-dialog")

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.save_button.enabled = False
        try:
            pc.export_image(self.d["cast"])
            state.toast("Saved! Share it anywhere.", "ok")
        except Exception as e:
            state.toast(str(getattr(e, "message", "") or e) or "The picture couldn't be made.", "error")
        finally:
            self.save_button.enabled = True

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        c = self.d["cast"]
        pc.share(router.href("cast", self.key), "%s's dream cast for %s" % ((c.get("user") or {}).get("name") or "A fan", c["character"]["name"]))

    @handle("report_button", "click")
    def report_button_click(self, **event_args):
        if pc.need_sign_in("Sign in to report something to the admins."):
            from ...Dialogs.Report import Report
            alert(Report(kind="casting", target=self.key), buttons=[], role="app-dialog")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Its swoons and comments go too. Your photos stay in your drawer.", title="Delete this collage?",
                   buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_casting", self.key) is not None:
                state.toast("Collage deleted")
                router.go("character", self.d["cast"]["character"]["key"])

    @handle("post_button", "click")
    def post_button_click(self, **event_args):
        body = (self.comment_box.text or "").strip()
        if not body:
            state.toast("Write a comment first.", "error")
            return
        spoiler = bool(self.spoiler_box.checked)
        chapter = (self.dom_nodes["chapter"].value or None) if spoiler else None
        self._busy(True)  # a second comment typed meanwhile would lose its words and its spoiler shield
        try:
            r = pc.ask("add_comment", self.key, body, spoiler, chapter)
        finally:
            self._busy(False)
        if r and r.get("kind"):
            if not pc.stopped(r, body):
                state.focus(self.comment_box)
                return
            r = state.call("ask_moderator", "comment", self.key, body, spoiler, chapter)
            if r:
                state.toast(r["message"], "ok")
        elif r:
            self.d["comments"].append(r["comment"])
        if r:
            self.comment_box.text = ""
            self.spoiler_box.checked = False
            self.dom_nodes["chapter"].value = ""
            self._shield()
            self._draw_comments()

    def _busy(self, on):
        self.post_button.enabled = self.comment_box.enabled = self.spoiler_box.enabled = not on
        self.dom_nodes["chapter"].disabled = on

    @handle("spoiler_box", "change")
    def spoiler_box_change(self, **event_args):
        self._shield()

    def _shield(self):
        pc.show(self.dom_nodes["chapter_label"], bool(self.spoiler_box.checked))
        self._note(None)

    def _note(self, event):
        k = self.dom_nodes["chapter"].value
        self.dom_nodes["chapter_note"].textContent = "Only people who have read that far get to see it." if k else "Don't know? Leave it empty: readers tap through a warning."
