"""Mood casts: a character without anybody's photo. A coat, the weather, the light and what they carry; if the member
likes, a voice in words, a small moodboard, a few lines, and a face drawn from simple parts. Nothing here can show a
real person, so it needs nobody's permission.

One mood per member per character (saving again changes it), counted on its own: a mood vote never mixes with the votes
for actors (Shelf.consensus). "Cast again after chapter 20" keeps the older one in cast_versions with that chapter; only
the newest counts. The words of a cast made after a chapter are shielded like comments (Reading).
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Kindness, Looks, Reading, Shelf


def _mood(key):
    return C.row_by_key(C.opt_table("moods"), key)


def _character(key):
    ch = C.row_by_key(app_tables.characters, key)
    if ch is None or (ch["status"] or "live") != "live" or ch["book"] is None or (ch["book"]["status"] or "live") != "live":
        return None
    return ch


def author_ids(book):
    """Members an admin has marked as this book's author. Their casts are shown apart and don't count as fan votes."""
    t = C.opt_table("author_invites")
    if t is None or book is None:
        return set()
    return {i["used_by"].get_id() for i in t.search(book=book, verified=True) if i["used_by"] is not None and not i["revoked"]}


def visible_moods(ch, **kw):
    t = C.opt_table("moods")
    return [] if t is None else [m for m in t.search(character=ch, **kw) if not m["hidden"]]


def card(m, me, authors=None, versions=False):
    ch, b, look = m["character"], m["book"], Looks.clean(m["look"])
    mine = me is not None and m["user"] == me
    chapter = int(m["chapter"] or 0)
    hidden = "" if mine else Reading.hides(chapter, False, Reading.reached(me, b) if chapter else 0)
    authors = author_ids(b) if authors is None else authors
    out = {"key": m["key"], "look": look, "line": Looks.scene_line(look), "voice": Looks.voice_line(look["voice"]), "alt": Looks.describe(look),
           "words": "" if hidden else (m["words"] or ""), "words_hidden": hidden if m["words"] else "", "chapter": chapter,
           "user": C.user_ref(m["user"]), "character": Shelf.char_ref(ch), "book": {"key": b["key"], "title": b["title"], "demo": bool(b["is_demo"])},
           "created": C.iso(m["created"]), "updated": C.iso(m["updated"] or m["created"]), "mine": mine, "hidden": bool(m["hidden"]),
           "author": m["user"] is not None and m["user"].get_id() in authors, "can_delete": mine or C.is_admin(me)}
    if versions:
        out["versions"] = older(m, me, "mood")
    return out


def older(row, me, kind):
    """The versions a member kept with "cast again after chapter N", newest first. Plain edits aren't shown."""
    t = C.opt_table("cast_versions")
    if t is None:
        return []
    far = Reading.reached(me, row["book"])
    out = []
    for v in t.search(tables.order_by("replaced", ascending=False), **{"mood" if kind == "mood" else "casting": row}):
        if not v["chapter"]:
            continue
        d, from_chapter = v["data"] or {}, int((v["data"] or {}).get("chapter") or 0)
        hidden = "" if me is not None and row["user"] == me else Reading.hides(from_chapter, False, far)
        x = {"key": v["key"], "chapter": int(v["chapter"]), "from": C.iso(v["started"]), "until": C.iso(v["replaced"]), "hidden": hidden}
        if kind == "mood":
            look = Looks.clean(d.get("look"))
            x.update(look=look, line=Looks.scene_line(look), words="" if hidden else d.get("words") or "")
        else:
            picks = []
            for p in d.get("picks") or []:
                ph = C.row_by_key(app_tables.photos, p.get("photo"))
                picks.append({"name": p.get("name") or "", "star": p.get("star") or "", "photo": Shelf.photo_key(ph),
                              "note": "" if hidden else p.get("note") or ""})
            x.update(picks=picks, caption="" if hidden else d.get("caption") or "", layout=d.get("layout") or "hero", tone=d.get("tone") or "rose")
        out.append(x)
    return out[:6]


def keep_version(kind, row, data, chapter=None):
    """Before a cast is changed: what it said until now, with its dates. chapter = the reader cast again after it
    (kept for everyone to see); None = a plain edit, kept only so that the chart of votes stays true."""
    t = C.opt_table("cast_versions")
    if t is None:
        return False
    t.add_row(key=C.token(12), kind=kind, user=row["user"], character=row["character"], chapter=chapter, data=data,
              started=row["updated"] or row["created"], replaced=C.now(), is_demo=False, **{"mood" if kind == "mood" else "casting": row})
    return True


def consensus(ch):
    """What the fans see: for each part of the scene (and the voice) the share of moods, and the scene they make together."""
    authors = author_ids(ch["book"])
    moods = [m for m in visible_moods(ch) if m["user"] is None or m["user"].get_id() not in authors]
    looks = [Looks.clean(m["look"]) for m in moods]
    n = len(looks)
    out = {"n": n, "look": None, "line": "", "voice": "", "parts": [], "voices": 0}
    if not n:
        return out

    def tally(part, values, order):
        rows = [{"value": k, "label": text, "votes": values.count(k)} for k, text in order if k in values]
        rows.sort(key=lambda r: -r["votes"])  # a tie keeps the order of the list
        total = max(1, len([v for v in values if v]))
        for r in rows:
            r["pct"] = int(round(100.0 * r["votes"] / total))
        return rows
    look: dict = {}
    names = {"coat": "Coat", "weather": "Weather", "light": "Light", "weapon": "Carries"}
    for part in Looks.COUNTED:
        rows = tally(part, [x[part] for x in looks], Looks.SCENE[part])
        look[part] = rows[0]["value"]
        out["parts"].append({"part": part, "name": names[part], "rows": rows[:4]})
    voice = {}
    for part in Looks.VOICE:
        rows = tally(part, [x["voice"].get(part) for x in looks], Looks.VOICE[part])
        if rows:
            voice[part] = rows[0]["value"]
    look["voice"] = voice
    colours = [c for x in looks for c in x["colours"]]
    look["colours"] = [k for k in sorted(set(colours), key=lambda k: -colours.count(k))][:3]
    look = Looks.clean(look)
    out.update(look=look, line=Looks.scene_line(look), voice=Looks.voice_line(voice), voices=len([1 for x in looks if x["voice"]]))
    return out


def author_card(ch, me):
    """How the book's author pictured this character, once an admin has given them the mark; else None."""
    authors = author_ids(ch["book"])
    for m in visible_moods(ch):
        if m["user"] is not None and m["user"].get_id() in authors:
            return card(m, me, authors)
    return None


def delete_row(m):
    for name in ("cast_versions", "reports", "held_texts"):
        t = C.opt_table(name)
        if t is not None:
            for r in t.search(mood=m):
                r.delete()
    m.delete()


# ----------------------------------------------------------------------------------------------- callables
@anvil.server.callable
def get_mood_builder(char_key=None):
    """The builder, open to visitors (publishing needs an account). Without a character: who can be cast."""
    from . import DemoData
    DemoData.ensure_loaded()
    me = C.me()
    if not char_key:
        books = sorted(app_tables.books.search(status="live"), key=lambda b: b["release"].isoformat() if b["release"] else "", reverse=True)
        return C.ok(options=Looks.options(), character=None,
                    books=[{"key": b["key"], "title": b["title"], "characters": [Shelf.char_ref(c) for c in Shelf.live_characters(b)]} for b in books[:60]])
    ch = _character(char_key)
    if ch is None:
        return C.fail("That character isn't open for casting.")
    b = ch["book"]
    t = C.opt_table("moods")
    mine = None
    if me is not None and t is not None:
        rows = t.search(user=me, character=ch)
        mine = rows[0] if len(rows) else None
    fans = consensus(ch)
    return C.ok(options=Looks.options(), character=dict(Shelf.char_ref(ch), blurb=ch["blurb"] or ""), book=Shelf.book_card(b, 0),
                mine=card(mine, me) if mine is not None else None, fans={"n": fans["n"], "line": fans["line"], "look": fans["look"]},
                reading=Reading.state(me, b), has_stars=me is not None and len(app_tables.castings.search(user=me, character=ch)) > 0,
                next_up=[c for c in (Shelf.char_ref(x) for x in Shelf.live_characters(b)) if c["key"] != ch["key"]][:6])


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_mood(char_key, look, words="", again=None):
    """Publish my mood for a character. again = N: a new cast after chapter N, the older one stays as "before chapter N"."""
    me = C.require_user()
    t = C.opt_table("moods")
    if t is None:
        return C.fail(C.SETTING_UP)
    ch = _character(char_key)
    if ch is None:
        return C.fail("That character isn't open for casting.")
    words = C.text(words, 400, multiline=True)
    names = [c["name"] for c in Shelf.live_characters(ch["book"])]
    stars = {p["star_name"] for p in app_tables.picks.search(character=ch)}
    hit = Kindness.check(words, stars, names, real=False, extra=C.get_setting("kind_words") or [])
    if hit:
        return dict(C.fail(hit["message"]), kind=hit)
    chapter = C.whole(again, 1, Reading.LAST) if again not in (None, "") else None
    if again not in (None, "") and chapter is None:
        return C.fail("Which chapter have you read? A number from 1 to %d." % Reading.LAST)
    if C.rate_limited("save_mood", 60, 3600):
        return C.fail("That's a lot of casting for one hour. Take a breather and come back soon.")
    look, now = Looks.clean(look), C.now()
    rows = t.search(user=me, character=ch)
    m = rows[0] if len(rows) else None
    created = m is None
    if m is None:
        m = t.add_row(key=C.token(12), user=me, character=ch, book=ch["book"], look=look, words=words, face=bool(look["face"]), chapter=chapter,
                      hidden=False, created=now, updated=now, is_demo=False)
    else:
        if chapter is not None and chapter <= int(m["chapter"] or 0):
            return C.fail("Your last cast was made after chapter %d. Pick a later chapter, or fix this cast instead." % int(m["chapter"]))
        old = {"look": m["look"], "chapter": m["chapter"]}
        if chapter is not None:
            old["words"] = m["words"] or ""
        keep_version("mood", m, old, chapter)
        fields: dict = dict(look=look, words=words, face=bool(look["face"]), updated=now)
        if chapter is not None:
            fields["chapter"] = chapter
        m.update(**fields)
    Reading.move_to(me, ch["book"], chapter)
    return C.ok(key=m["key"], created=created, again=chapter)


@anvil.server.callable
def get_look(key):
    """One mood cast, with the versions its maker kept."""
    me = C.me()
    m = _mood(key)
    if m is None or (m["hidden"] and not (C.is_admin(me) or (me is not None and m["user"] == me))) or not Shelf.can_see_book(m["book"], me):
        return C.fail("That cast is gone.")
    authors = author_ids(m["book"])
    more = sorted([o for o in visible_moods(m["character"]) if o != m], key=lambda o: o["updated"], reverse=True)[:6]
    return C.ok(mood=card(m, me, authors, versions=True), more=[card(o, me, authors) for o in more], reading=Reading.state(me, m["book"]))


@anvil.server.callable(require_user=True)
def delete_mood(key):
    me = C.require_user()
    m = _mood(key)
    if m is None:
        return C.ok()
    if m["user"] != me and not C.is_admin(me):
        return C.fail("You can only delete your own casts.")
    delete_row(m)
    return C.ok()


def mine_in(book, me):
    """character key -> my mood key, for one book."""
    t = C.opt_table("moods")
    if t is None or me is None:
        return {}
    return {m["character"]["key"]: m["key"] for m in t.search(user=me, book=book) if m["character"] is not None}


def of_user(user, me):
    t = C.opt_table("moods")
    if t is None:
        return []
    rows = [m for m in t.search(tables.order_by("updated", ascending=False), user=user) if not m["hidden"] or (me is not None and user == me)]
    return [card(m, me) for m in rows if m["book"] is not None and (m["book"]["status"] or "live") == "live"]


# ----------------------------------------------------------------------------------------------- how it changed
MIN_VOTES, MIN_DAYS = 5, 2


@anvil.server.callable
def get_history(char_key, what="stars"):
    """How the fans' choice moved, from the votes' real dates. what: "stars" or a part of the scene (coat, weather ...).
    A vote counts from the day it was cast in that form. Before versions were kept, an edited collage only has its last
    date, so it starts there: nothing is filled in. Too few votes or days: ready is False and the page says so."""
    ch = _character(char_key)
    if ch is None:
        return C.fail("That character isn't on PerfectCast.")
    if what != "stars" and what not in Looks.COUNTED:
        what = "stars"
    spans, names = [], {}
    versions = C.opt_table("cast_versions")
    authors = author_ids(ch["book"])

    def fan(row):
        return row is not None and not row["hidden"] and (row["user"] is None or row["user"].get_id() not in authors)
    if what == "stars":
        current = {c.get_id(): [] for c in app_tables.castings.search(character=ch) if fan(c)}
        rows = {}
        for p in app_tables.picks.search(character=ch):
            cid = p["casting"].get_id() if p["casting"] is not None else None
            if cid in current:
                current[cid].append(p["star_key"])
                rows[cid] = p["casting"]
                names[p["star_key"]] = p["star_name"]
        spans = [(rows[cid]["updated"] or rows[cid]["created"], None, set(keys)) for cid, keys in current.items() if keys]
        old = versions.search(character=ch, kind="stars") if versions is not None else []
        for v in old:
            if fan(v["casting"]):
                picks = (v["data"] or {}).get("picks") or []
                for p in picks:
                    names.setdefault(p.get("star"), p.get("name"))
                spans.append((v["started"], v["replaced"], {p.get("star") for p in picks}))
    else:
        names = dict(Looks.SCENE[what])
        spans = [(m["updated"] or m["created"], None, {Looks.clean(m["look"])[what]}) for m in visible_moods(ch) if fan(m)]
        old = versions.search(character=ch, kind="mood") if versions is not None else []
        spans += [(v["started"], v["replaced"], {Looks.clean((v["data"] or {}).get("look"))[what]}) for v in old if fan(v["mood"])]
    spans = [s for s in spans if s[0] is not None]
    now, votes = C.now(), len([s for s in spans if s[1] is None])
    first = min([s[0] for s in spans]) if spans else None
    days = (now - first).total_seconds() / 86400.0 if first else 0
    if votes < MIN_VOTES or days < MIN_DAYS:
        return C.ok(ready=False, what=what, votes=votes, need=MIN_VOTES, since=C.iso(first), young=votes >= MIN_VOTES)
    steps = min(12, max(3, int(days) + 1))
    points: list = []
    for i in range(steps):
        at = first + (now - first) * i / (steps - 1)
        live = [s for s in spans if s[0] <= at and (s[1] is None or s[1] > at)]
        points.append({"at": C.iso(at), "votes": len(live), "count": {}})
        for _, _, keys in live:
            for k in keys:
                points[-1]["count"][k] = points[-1]["count"].get(k, 0) + 1
    last = points[-1]["count"]
    top = sorted(last, key=lambda k: (-last[k], names.get(k) or k))[:3]
    series = [{"key": k, "name": names.get(k) or k, "pct": [int(round(100.0 * p["count"].get(k, 0) / max(1, p["votes"]))) for p in points]} for k in top]
    return C.ok(ready=True, what=what, votes=votes, since=C.iso(first), series=series, points=[{"at": p["at"], "votes": p["votes"]} for p in points])
