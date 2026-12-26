import anvil.js
import anvil.server
from anvil import *

from ._anvil_designer import EventTemplate
from ... import pc, router, state


class Event(EventTemplate):
    """#event/<key>: a creator's cast vote on one book. Anybody with the link can read it and tap their choices; sending
    them needs an account (the choices wait in this browser). After the closing time the same address is the result."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self.dom_nodes["ballot"].addEventListener("click", anvil.js.report_exceptions(self._tap))
        self._load()

    def _load(self):
        self.d = d = anvil.server.call("get_event", self.key)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "This event isn't here."
            return
        e, b = d["event"], d["book"]
        self.title = e["title"]
        kept = pc.kept("event-" + self.key) or {}
        self.choice = {q["id"]: o["id"] for q in d["questions"] for o in q["options"] if o["mine"]}
        self.sent = dict(self.choice)
        if e["open"]:
            self.choice.update({k: v for k, v in kept.items() if k not in self.choice})
        self.cover.book = b
        pc.link(n["cover_link"], router.href("book", b["key"]))
        pc.link(n["book_link"], router.href("book", b["key"]))
        n["title"].textContent = e["title"]
        n["by"].textContent = "%s asks: who should play %s?" % (e["creator"], b["title"]) if any(q["kind"] == "stars" for q in d["questions"]) else "%s asks: how do you picture %s?" % (e["creator"], b["title"])
        n["unchecked"].textContent = "An example event with made-up votes for a made-up book." if e.get("demo") else "(the name they typed; we haven't checked it)"
        n["intro"].textContent = e["intro"]
        pc.show(n["intro"], bool(e["intro"]))
        left = pc.window.PCX.left(e["closes"])
        n["when"].textContent = "Closes %s" % pc.window.PCX.when(e["closes"]) if e["open"] else "Closed %s" % pc.window.PCX.when(e["closes"])
        zone = pc.window.PCX.zone()
        n["zone"].textContent = ("%s%s" % (left + ". " if e["open"] and left else "", "Your time zone: %s." % zone if zone else "Shown in your own time zone."))
        if e["link"]:
            n["link_line"].innerHTML = 'Their link: <a href="%s" target="_blank" rel="nofollow noopener noreferrer ugc">%s</a>' % (pc.esc(e["link"]), pc.esc(e["link"].replace("https://", "").rstrip("/")))
        elif e["link_paused"]:
            n["link_line"].textContent = "Their link is switched off while a moderator looks at it."
        pc.show(n["link_line"], bool(e["link"] or e["link_paused"]))
        n["count"].textContent = "%s so far." % state.plural(d["voters"], "person has voted", "people have voted") if e["open"] else "%s voted%s." % (
            state.plural(d["voters"], "person", "people"), ", %d of them with an account made while the vote was open" % d["new_accounts"] if d["new_accounts"] else "")
        self.close_button.visible = bool(e["can_close"] and e["open"])
        self.delete_button.visible = bool(e["can_close"])
        self.report_button.visible = not e["host"]
        self.picture_button.visible = not e["open"] and d["voters"] > 0
        pc.show(n["send_bar"], e["open"])
        self._draw()

    def _draw(self):
        out, is_open = [], self.d["event"]["open"]
        for q in self.d["questions"]:
            options = []
            for o in q["options"]:
                on = self.choice.get(q["id"]) == o["id"]
                pic = '<span class="pcx-q-pic">%s</span>' % pc.window.PCX.look(pc.js(o["look"])) if q["kind"] == "mood" else ""
                result = '<span class="pcx-q-n">%d%% · %s</span><i class="pcx-q-bar" style="width:%d%%"></i>' % (o["pct"], state.plural(o["votes"], "vote"), o["pct"]) if q["show"] else ""
                options.append('<button type="button" data-q="%s" data-o="%s" data-key="%s-%s" class="%s" aria-pressed="%s" %s>%s<span class="pcx-q-t">%s%s</span>%s</button>' % (
                    q["id"], o["id"], q["id"], o["id"], ("on " if on else "") + ("wins" if o["wins"] else ""), "true" if on else "false", "" if is_open else "disabled",
                    pic, pc.esc(o["label"]), ' <em>the vote\'s pick</em>' if o["wins"] else " <em>your vote</em>" if o["mine"] else "", result))
            hint = "" if not is_open else "Vote to see how it stands." if not q["show"] else "Tap another one to change your vote."
            out.append('<section class="pcx-q"><h2>%s <small>%s</small></h2><div class="pcx-q-o %s">%s</div><p class="small muted">%s</p></section>' % (
                pc.esc(q["name"]), pc.esc(q["role"]), "moods" if q["kind"] == "mood" else "", "".join(options), hint))
        self.dom_nodes["ballot"].innerHTML = "".join(out)
        fresh = [k for k, v in self.choice.items() if self.sent.get(k) != v]
        self.send_button.enabled = bool(fresh)
        self.dom_nodes["send_note"].textContent = ("%s to send." % state.plural(len(fresh), "choice")) if fresh else "Your votes are in. Thank you!" if self.sent else "Tap your choices first."

    def _tap(self, event):
        b = event.target.closest("button[data-o]")
        if not b or not self.d["event"]["open"]:
            return
        self.choice[b.getAttribute("data-q")] = b.getAttribute("data-o")
        pc.keep("event-" + self.key, self.choice)
        key = b.getAttribute("data-key")
        self._draw()
        hit = self.dom_nodes["ballot"].querySelector('[data-key="%s"]' % key)
        if hit:
            hit.focus()

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        if not pc.need_sign_in("Sign up to send your votes. Your choices are kept."):
            return
        fresh = {k: v for k, v in self.choice.items() if self.sent.get(k) != v}
        self.send_button.enabled = False
        r = state.call("vote_event", self.key, fresh)
        if r:
            pc.keep("event-" + self.key, None)
            pc.hearts()
            state.toast("Your votes are in!", "ok")
        self._load()

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        pc.share(router.href("event", self.key), self.d["event"]["title"])

    @handle("picture_button", "click")
    def picture_button_click(self, **event_args):
        rows = []
        for q in self.d["questions"]:
            best = [o for o in q["options"] if o["wins"]]
            if best:
                rows.append({"name": q["name"], "role": q["role"], "look": best[0].get("look"), "line": "%s, %d%%" % (best[0]["label"], best[0]["pct"]), "star": ""})
        pc.programme(dict(self.d["book"], title=self.d["event"]["title"]), rows)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        if confirm("The result opens for everyone. You can't open it again.", title="Close the vote now?", buttons=[("Cancel", False), ("Close it", True)], role="app-dialog"):
            if state.call("close_event", self.key):
                self._load()

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("All its votes go too. This can't be undone.", title="Delete this event?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_event", self.key) is not None:
                state.toast("Event deleted")
                router.go("book", self.d["book"]["key"])

    @handle("report_button", "click")
    def report_button_click(self, **event_args):
        if pc.need_sign_in("Sign in to report something to the admins."):
            from ...Dialogs.Report import Report
            alert(Report(kind="event", target=self.key), buttons=[], role="app-dialog")
