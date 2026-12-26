import anvil.server
from anvil import *

from ._anvil_designer import MoodCastTemplate
from ... import pc, router, state


class MoodCast(MoodCastTemplate):
    """#look/<key>: one fan's mood for a character, as a scene, with its words, moodboard and voice, and the versions
    from before a later chapter. Words that need a chapter the reader hasn't reached are never sent."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        d = anvil.server.call("get_look", self.key)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "That cast is gone."
            return
        self.m = m = d["mood"]
        ch, user, look = m["character"], m.get("user") or {}, m["look"]
        self.title = "%s's %s" % (user.get("name") or "A fan", ch["name"])
        self.stage.look = look
        pc.show(n["hidden_note"], bool(m["hidden"]))
        n["for_link"].textContent = "%s · %s" % (ch["role_label"], m["book"]["title"])
        pc.link(n["for_link"], router.href("character", ch["key"]))
        n["name"].textContent = ch["name"]
        n["avatar"].textContent = state.initials(user.get("name"))
        n["user_link"].textContent = user.get("name") or "a fan"
        if user.get("id"):
            pc.link(n["user_link"], router.href("fan", user["id"]))
        else:
            n["user_link"].removeAttribute("href")
        pc.show(n["author"], bool(m["author"]))
        n["ago"].textContent = state.ago(m["updated"]) + (" · after chapter %d" % m["chapter"] if m["chapter"] else "")
        n["words"].textContent = m["words"]
        pc.show(n["words"], bool(m["words"]))
        pc.show(n["shield"], bool(m["words_hidden"]))
        n["shield"].innerHTML = 'The words were written after chapter %d. <a href="%s">Tell us how far you\'ve read</a> to see them.' % (m["chapter"], router.href("book", m["book"]["key"]))
        facts = [("The scene", m["line"])] + ([("How they sound", m["voice"])] if m["voice"] else [])
        n["facts"].innerHTML = "".join("<dt>%s</dt><dd>%s</dd>" % (a, pc.esc(b)) for a, b in facts)
        board = look["colours"] or look["textures"] or look["objects"]
        pc.show(n["extra"], bool(board or look["face"]))
        pc.show(n["face"], bool(look["face"]))
        if look["face"]:
            self.face_look.alt = m["alt"]
            self.face_look.look = look
        pc.show(n["board"], bool(board))
        n["board"].innerHTML = pc.window.PCX.board(pc.js(look))
        self.own_button.text = "Change it" if m["mine"] else "Cast yours"
        self.delete_button.visible = bool(m["can_delete"])
        self.report_button.visible = not m["mine"]
        pc.show(n["older"], bool(m.get("versions")))
        self.older_panel.items = m.get("versions") or []
        pc.show(n["more"], bool(d["more"]))
        n["more_title"].textContent = "More moods for " + ch["name"]
        pc.link(n["more_link"], router.href("character", ch["key"]))
        self.more_panel.items = d["more"]

    @handle("own_button", "click")
    def own_button_click(self, **event_args):
        if self.m["mine"]:
            pc.keep("mood", None)
        router.go("mood", self.m["character"]["key"])

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        pc.share(router.href("look", self.key), "How I picture " + self.m["character"]["name"])

    @handle("report_button", "click")
    def report_button_click(self, **event_args):
        if pc.need_sign_in("Sign in to report something to the admins."):
            from ...Dialogs.Report import Report
            alert(Report(kind="mood", target=self.key), buttons=[], role="app-dialog")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Its older versions go too. This can't be undone.", title="Delete this cast?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_mood", self.key) is not None:
                state.toast("Cast deleted")
                router.go("character", self.m["character"]["key"])
