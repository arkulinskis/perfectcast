import anvil.js
import anvil.server
from anvil import *

from ._anvil_designer import CharacterTemplate
from ... import pc, router, state


class Character(CharacterTemplate):
    """#character/<key>: one character. The scene most fans see (3D), what they chose, the author's own cast, every
    mood, how the choice changed over time; then the actors fans name (podium + bars) and every collage. Open to everyone."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self.sort, self.what = "loved", ""
        self.dom_nodes["what"].addEventListener("click", anvil.js.report_exceptions(self._what))
        if self._load():
            self._history("coat")

    def _load(self):
        d = anvil.server.call("get_character", self.key, self.sort)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "That character isn't here."
            return False
        c, b = d["character"], d["book"]
        self.title = c["name"]
        pc.link(n["cover_link"], router.href("book", b["key"]))
        self.cover.book = b
        n["role"].textContent = c.get("role_label") or ""
        n["name"].textContent = c["name"]
        n["book_link"].textContent = b["title"]
        pc.link(n["book_link"], router.href("book", b["key"]))
        n["author"].textContent = "by " + (b.get("author") or "")
        n["blurb"].textContent = c.get("blurb") or ""
        pc.show(n["blurb"], bool(c.get("blurb")))
        live = b.get("status") == "live"
        self.cast_button.visible = self.actor_button.visible = self.cast_button_2.visible = live
        self.cast_button.text = "Change my cast" if d.get("my_mood") else "Cast " + c["name"].split(" ")[0]
        self.cast_button.role = ["btn", "btn-primary", "btn-lg", "ic-edit" if d.get("my_mood") else "ic-sparkle"]
        self.actor_button.text = self.cast_button_2.text = "Edit my collage" if d.get("mine") else "Name an actor"
        self._draw_mood(d, c)
        self.sibs_panel.items = [{"href": router.href("character", s["key"]), "label": s["name"], "face": s.get("photo"),
                                  "on": bool(s.get("current")), "cls": ""} for s in d.get("siblings") or []]
        cons = d.get("consensus") or []
        top = cons[:3]
        order = [1, 0, 2] if len(top) >= 3 else ([1, 0] if len(top) == 2 else [0] if top else [])
        self.podium_panel.items = [{"href": router.href("stars", top[i]["star"]), "name": top[i]["name"], "photo": top[i].get("photo"),
                                    "thumb": i > 0, "rank": i + 1, "style": "cp",
                                    "line": "%d%% · %s" % (top[i]["pct"], state.plural(top[i]["votes"], "vote"))} for i in order]
        n["podium"].style.gridTemplateColumns = "1fr 1.25fr 1fr" if len(top) >= 3 else "repeat(%d, minmax(0, 1fr))" % max(1, len(top))
        pc.show(n["podium"], bool(top))
        pc.show(n["no_pick"], not top)
        self.bars_panel.items = cons
        pc.show(n["no_votes"], not cons)
        self._draw_studio(d.get("official"), top[0] if top else None)
        pc.show(n["duel_link"], bool(d.get("duel_ready")))
        pc.link(n["duel_link"], router.href("duel", c["key"]))
        n["total"].textContent = state.plural(d.get("total") or 0, "collage")
        self.sort_loved.classes["on"] = self.sort == "loved"
        self.sort_new.classes["on"] = self.sort == "new"
        casts = []
        for x in d.get("castings") or []:
            x = dict(x)
            x["_no_for"] = True
            casts.append(x)
        self.casts_panel.items = casts
        self.no_casts.visible = not casts
        n["empty_line"].textContent = "A collage names up to six actors for %s. A picture isn't needed." % c["name"]
        return True

    def _draw_mood(self, d, c):
        """What the fans' moods add up to: the scene, the share of each choice, the author's own cast, every mood."""
        n, mood = self.dom_nodes, d["mood"]
        k = mood["n"]
        self.stage.look = mood["look"] or {"coat": "cloak", "weather": "stars", "light": "moon", "weapon": "none"}
        n["mood_h"].textContent = "How %s them" % state.plural(k, "fan pictures", "fans picture") if k else "Nobody has pictured them yet"
        n["mood_line"].textContent = mood["line"] if k else "An empty stage. The first cast decides how it looks."
        n["shares"].innerHTML = "".join('<p><span>%s</span><em>%s</em></p>' % (p["name"], ", ".join("%s <b>%d%%</b>" % (pc.esc(r["label"]), r["pct"]) for r in p["rows"][:2])) for p in mood["parts"]) if k > 2 else (
            '<p class="muted">Too few casts to speak of a favourite.</p>' if k else "")
        v = d["voices"]["count"]
        pc.link(n["voices"], router.href("voices", self.key))
        n["voices"].textContent = ("They hear: %s." % mood["voice"].lower() if mood["voice"] else "How do they sound?") + (" Listen to %s." % state.plural(v, "reading") if v else " Read a line yourself.")
        a = d.get("author")
        pc.show(n["author_box"], bool(a))
        if a:
            self.author_look.alt, self.author_look.look = a["alt"], a["look"]
            n["author_words"].textContent = a["words"] or a["line"]
            n["author_name"].textContent = (a.get("user") or {}).get("name") or "The author"
            pc.link(n["author_name"], router.href("look", a["key"]))
            n["author_note"].textContent = "An example: this author is made up." if a["book"].get("demo") else "Shown apart, and not counted as a fan's vote."
        moods = [m for m in d.get("moods") or [] if not m.get("author")]
        pc.show(n["moods"], bool(moods))
        n["moods_h"].textContent = "Every mood" if k <= len(moods) else "The newest moods"
        self.moods_panel.items = moods

    def _what(self, event):
        b = event.target.closest("button[data-w]")
        if b:
            self._history(b.getAttribute("data-w"))

    def _history(self, what):
        """The votes over time, from their real dates. Too few votes: it says so and draws nothing."""
        n = self.dom_nodes
        for b in pc.loose(n["what"].querySelectorAll("button")):
            on = b.getAttribute("data-w") == what
            b.classList.toggle("on", on)
            b.setAttribute("aria-pressed", "true" if on else "false")
        r = anvil.server.call_s("get_history", self.key, what)
        n["chart"].innerHTML = ""
        if not r.get("ok"):
            return
        if r["ready"]:
            pc.window.PCX.chart(n["chart"], pc.js(r))
            n["chart_note"].textContent = "%s, counted from the day each was cast." % state.plural(r["votes"], "vote")
        else:
            n["chart_note"].textContent = "The votes are too new to show a change. Come back in a few days." if r.get("young") else "%s so far. We draw the line from %d votes on." % (
                state.plural(r["votes"], "vote"), r["need"])

    def _draw_studio(self, off, top):
        """The studio's casting (when a film or series has been announced) next to the fans' pick."""
        n = self.dom_nodes
        pc.show(n["studio"], bool(off))
        if not off:
            return
        n["studio_name"].textContent = off["name"]
        pc.show(n["studio_src"], bool(off.get("source")))
        if off.get("source"):
            pc.link(n["studio_src"], off["source"])
        n["fans_name"].textContent = top["name"] if top else "nobody yet"
        if not top:
            text, kind = "Waiting for the fans", "brand"
        elif off.get("agree"):
            text, kind = "The fans agree", "good"
        elif off.get("rank"):
            text, kind = "Fans rank them #%d · %d%%" % (off["rank"], off.get("pct") or 0), "warn"
        else:
            text, kind = "No fan has cast them", "bad"
        n["verdict"].textContent = text
        n["verdict"].className = "ui-badge " + kind

    def sort_click(self, event):
        self.sort = event.currentTarget.getAttribute("data-sort")
        self._load()

    def _actor(self):
        if pc.need_sign_in("Sign up to name the actors you see."):
            router.go("castedit", self.key)

    @handle("cast_button", "click")
    def cast_button_click(self, **event_args):
        router.go("mood", self.key)

    @handle("actor_button", "click")
    def actor_button_click(self, **event_args):
        self._actor()

    @handle("cast_button_2", "click")
    def cast_button_2_click(self, **event_args):
        self._actor()
