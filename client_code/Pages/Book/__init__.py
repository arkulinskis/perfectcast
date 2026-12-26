import anvil.js
import anvil.server
from anvil import *

from ._anvil_designer import BookTemplate
from ... import pc, router, state


class Book(BookTemplate):
    """#book/<key>: one book. Cover, blurb, tropes, spice; the cast as a theatre programme (every character with the
    fans' mood and the actor they name most); my private place in the book; creators' cast votes; where to find it; the
    latest collages; books that share its tropes. Open to everyone."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        d = anvil.server.call("get_book", self.key)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "That book isn't here."
            return
        self.d = d
        b = d["book"]
        self.title = b["title"]
        if b.get("cover"):
            n["bg"].style.backgroundImage = "url('%s')" % pc.photo(b["cover"], True)
        self.cover.book = b
        n["title"].textContent = b["title"]
        n["by"].textContent = "by %s · %s" % (b.get("author") or "", pc.series_line(b))
        pc.set_when(n["when"], b.get("release"))
        self.spice.level = b.get("spice") or 0
        n["casts"].textContent = state.plural(b.get("casts") or 0, "collage")
        n["fans"].textContent = state.plural(d.get("fans") or 0, "fan")
        n["blurb"].textContent = b.get("blurb") or ""
        pc.show(n["blurb"], bool(b.get("blurb")))
        self.tropes_panel.items = [{"label": t} for t in b.get("tropes") or []]
        pc.show(n["edit_link"], bool(d.get("can_edit")))
        live = b.get("status") == "live"
        pc.show(n["pending"], not live)
        self.suggest_button.visible = live
        chars = []
        for c in d["characters"]:
            c = dict(c)
            c["_live"], c["_mine"], c["_mood"] = live, (d.get("my") or {}).get(c["key"]), (d.get("my_moods") or {}).get(c["key"])
            chars.append(c)
        self.chars_panel.items = chars
        pc.show(n["recent"], bool(d.get("recent")))
        self.recent_panel.items = d.get("recent") or []
        n["prog_title"].textContent = b["title"]
        pc.show(n["example"], bool(b.get("demo")))
        pc.show(n["aside"], live)
        self.place.fill(b["key"], d["reading"])
        self.place.add_event_handler("x-moved", self._moved)
        self._draw_want()
        self.events_panel.items = d.get("events") or []
        pc.show(n["no_events"], not d.get("events"))
        self._draw_shops()
        pc.show(n["similar"], bool(d.get("similar")))
        n["similar_list"].innerHTML = "".join('<li><a href="%s">%s</a> <span class="muted">by %s. Also: %s.</span></li>' % (
            router.href("book", x["key"]), pc.esc(x["title"]), pc.esc(x["author"]), pc.esc(", ".join(x["shared"]).lower())) for x in d.get("similar") or [])

    def _moved(self, **event_args):
        self.d["reading"] = event_args["reading"]
        self._draw_want()

    def _draw_want(self):
        r = self.d["reading"]
        self.want_button.visible = not r["finished"] and not r["chapter"]
        self.want_button.text = "On your want-to-read shelf" if r["want"] else "Want to read"
        self.want_button.role = ["btn", "btn-sm", "btn-soft" if r["want"] else "", "ic-check" if r["want"] else "ic-plus"]

    def _draw_shops(self):
        """Shop links for the reader's country. A link that pays carries the words "Ad, paid link" right beside it."""
        n, s = pc.loose(self.dom_nodes), self.d.get("shops")
        pc.show(n["shops"], bool(s))
        if not s:
            return
        known = [k for k, _ in s["countries"]]
        if known and not n["country"].options.length:
            n["country"].innerHTML = "".join('<option value="%s">%s</option>' % (k, pc.esc(v)) for k, v in s["countries"])
            here = pc.window.PCX.country()
            n["country"].value = here if here in known else known[0]
            n["country"].addEventListener("change", anvil.js.report_exceptions(lambda e: self._draw_shops()))
            pc.show(n["country_label"], len(known) > 1)
        links = [x for x in s["links"] if x["country"] in ("", n["country"].value if known else "")]
        rows = ['<li><a href="%s" target="_blank" referrerpolicy="no-referrer" rel="%s">%s</a>%s</li>' % (
            pc.esc(x["url"]), "nofollow sponsored noopener noreferrer" if x["paid"] else "nofollow noopener noreferrer", pc.esc(x["name"]),
            ' <span class="ui-badge warn">Ad, paid link</span>' if x["paid"] else "") for x in links]
        rows.append('<li><a href="%s" target="_blank" referrerpolicy="no-referrer" rel="noopener noreferrer">Borrow it: look in libraries near you</a></li>' % pc.esc(s["library"]))
        n["shop_links"].innerHTML = "<ul>%s</ul>" % "".join(rows)
        n["shop_note"].textContent = ("PerfectCast earns a little when you buy through a paid link. " if any(x["paid"] for x in links) else "") + "We don't count or follow what you click." + (
            " (Only admins see this on an example book.)" if s["preview"] else "")

    @handle("want_button", "click")
    def want_button_click(self, **event_args):
        if pc.need_sign_in("Sign up to keep a want-to-read shelf."):
            r = state.call("set_reading", self.key, None, False, not self.d["reading"]["want"])
            if r:
                self.d["reading"] = r["reading"]
                self._draw_want()

    @handle("event_button", "click")
    def event_button_click(self, **event_args):
        router.go("eventnew", self.key)

    @handle("picture_button", "click")
    def picture_button_click(self, **event_args):
        rows = []
        for c in self.d["characters"]:
            top = (c.get("top") or [None])[0]
            if c["mood"]["look"] or top:
                rows.append({"name": c["name"], "role": c["role_label"], "look": c["mood"]["look"], "line": c["mood"]["line"], "star": top["name"] if top else ""})
        pc.programme(self.d["book"], rows)

    @handle("jump_button", "click")
    def jump_button_click(self, **event_args):
        self.dom_nodes["cast_section"].scrollIntoView(pc.js({"behavior": "smooth"}))

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        pc.share(router.href("book", self.key), self.d["book"]["title"])

    @handle("suggest_button", "click")
    def suggest_button_click(self, **event_args):
        if not pc.need_sign_in("Sign up to add missing characters."):
            return
        from ...Dialogs.SuggestChar import SuggestChar
        msg = alert(SuggestChar(book_key=self.key, roles=self.d.get("roles")), buttons=[], role="app-dialog")
        if msg:
            state.toast(msg, "ok")
