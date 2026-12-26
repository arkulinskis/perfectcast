import anvil.server
from anvil import *

from ._anvil_designer import EventNewTemplate
from ... import pc, router, state


class EventNew(EventNewTemplate):
    """#eventnew/<bookKey> (members): open a cast vote on one book. The closing time defaults to the evening of the
    release, when that is still ahead (a release-day event), else a week from now."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self.d = d = anvil.server.call("event_draft", self.key)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "That book isn't here."
            return
        b = d["book"]
        n["book_link"].textContent = b["title"]
        pc.link(n["book_link"], router.href("book", b["key"]))
        self.creator_box.text = d.get("name") or ""
        self.title_box.text = ("Cast %s with me" % b["title"])[:90]
        for box, limit in ((self.creator_box, 60), (self.title_box, 90), (self.intro_box, 400), (self.link_box, 300)):
            state.set_control_attr(box, "maxlength", limit)
        days = pc.days(b.get("release"))
        on_release = days is not None and 0 < days < d["max_days"]
        n["closes"].value = pc.window.PCX.localIn(7, "%sT20:00" % b["release"][:10] if on_release else None)
        zone = pc.window.PCX.zone()
        n["zone"].textContent = "%s%s everyone sees it in their own." % ("That's the evening of release day. " if on_release else "", "In your time zone (%s);" % zone if zone else "In your time zone;")
        n["ballot_note"].textContent = "Tick the characters. For each one, your followers choose between two to %d actors' names or drawn moods." % d["max_options"]
        rows = [dict(c, _on=i == 0, _kind="mood" if c["moods"] or not c["stars"] else "stars", _looks=list(c["moods"]), _names="\n".join(c["stars"]), _options=d["options"],
                     _max=d["max_options"]) for i, c in enumerate(d["characters"])]
        self.rows = rows
        self.ballot_panel.items = rows

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        ballot = []
        for r in [row.read() for row in pc.loose(self.ballot_panel.get_components())]:
            if not r["_on"]:
                continue
            options = [{"look": x["look"]} for x in r["_looks"]] if r["_kind"] == "mood" else [{"label": x.strip()} for x in r["_names"].split("\n") if x.strip()]
            ballot.append({"character": r["key"], "kind": r["_kind"], "options": options})
        data = {"creator": self.creator_box.text or "", "title": self.title_box.text or "", "intro": self.intro_box.text or "", "link": (self.link_box.text or "").strip(),
                "closes": pc.window.PCX.toUtc(self.dom_nodes["closes"].value), "ballot": ballot}
        self.save_button.enabled = False
        try:
            r = pc.ask("create_event", self.key, data)
        finally:
            self.save_button.enabled = True
        if r and r.get("kind"):
            pc.stopped(r, r["kind"].get("words") or "", can_ask=False)
        elif r:
            state.toast("Your vote is open. Share the link!", "ok")
            router.go("event", r["key"])
