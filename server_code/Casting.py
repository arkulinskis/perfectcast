"""Casting: a fan's collage of celebrities for one character, plus swoons (hearts), comments and reports.

Each fan has at most one collage per character (saving again updates it). A collage holds 1 to 6 picks:
a celebrity's name, optionally one of the fan's own photos (Photos.py), and a short "why".
"""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Events, Kindness, Moods, Photos, Reading, Shelf

MAX_PICKS = 6
LAYOUTS = ("hero", "grid", "polaroid", "strip")
TONES = ("rose", "violet", "crimson", "midnight")
REASONS = {"rude": "Rude or hateful", "spam": "Spam or ads", "explicit": "Explicit picture",
           "privacy": "Private person or stolen photo", "link": "The link looks wrong",
           "pretend": "Pretends to be somebody", "other": "Something else"}


def _casting(key):
    return app_tables.castings.get(key=key) if isinstance(key, str) and key else None


def _mine(me, ch):
    """My collage of this character (the first one, should two ever exist), or None."""
    rows = app_tables.castings.search(user=me, character=ch)
    return rows[0] if len(rows) else None


def kind_problem(text, c_stars, book):
    """Kindness rules for words on a collage of real people: None, or the reply that stops them."""
    hit = Kindness.check(text, c_stars, [ch["name"] for ch in Shelf.live_characters(book)], extra=C.get_setting("kind_words") or [])
    return dict(C.fail(hit["message"]), kind=hit) if hit else None


def _character(key):
    ch = app_tables.characters.get(key=key) if isinstance(key, str) and key else None
    if ch is None or (ch["status"] or "live") != "live" or ch["book"] is None or (ch["book"]["status"] or "live") != "live":
        return None
    return ch


def comment_dict(x, me, casting_owner=None, far=0):
    """A comment for one reader. far = the chapter they have reached: words they haven't reached are never sent."""
    mine = me is not None and x["user"] == me
    chapter, spoiler = int(C.col(x, "chapter", 0)), bool(C.col(x, "spoiler", False))
    shield = "" if mine else Reading.hides(chapter, spoiler, far)
    return {"id": x.get_id(), "body": "" if shield else x["body"], "shield": shield, "chapter": chapter, "created": C.iso(x["created"]), "user": C.user_ref(x["user"]),
            "mine": mine, "can_delete": mine or C.is_admin(me) or (me is not None and casting_owner == me),
            "spoiler": spoiler}


def delete_casting_row(c):
    """A collage and everything hanging off it (picks, swoons, comments, reports). Photos stay in the drawer."""
    for x in app_tables.comments.search(casting=c):
        for r in app_tables.reports.search(comment=x):
            r.delete()
        x.delete()
    for t in (app_tables.picks, app_tables.hearts, app_tables.reports, C.opt_table("cast_versions"), C.opt_table("held_texts")):
        for r in t.search(casting=c) if t is not None else []:
            r.delete()
    duels = C.opt_table("duels")
    if duels is not None:
        for side in ("winner", "loser"):
            for r in duels.search(**{side: c}):
                r.delete()
    c.delete()


# ----------------------------------------------------------------------------------------------- reading
@anvil.server.callable
def get_cast(key):
    """One collage, its comments, and a few more collages of the same character."""
    me = C.me()
    c = _casting(key)
    if c is None or (c["hidden"] and not (C.is_admin(me) or (me is not None and c["user"] == me))):
        return C.fail("That collage is gone.")
    hearted = Shelf.hearted_ids(me)
    comments = sorted([x for x in app_tables.comments.search(casting=c) if not x["hidden"]], key=lambda x: x["created"])
    more = [o for o in Shelf.visible_castings(character=c["character"]) if o != c]
    more.sort(key=lambda o: int(o["hearts"] or 0), reverse=True)
    far = Reading.reached(me, c["book"])
    return C.ok(cast=Shelf.casting_card(c, me, hearted), comments=[comment_dict(x, me, c["user"], far) for x in comments],
                reading=Reading.state(me, c["book"]), versions=Moods.older(c, me, "stars"), chapter=int(C.col(c, "chapter", 0)),
                more=[Shelf.casting_card(o, me, hearted) for o in more[:4]], reasons=REASONS)


@anvil.server.callable
def reveal_comment(comment_id):
    """The words of a spoiler nobody knows the chapter of, sent once the reader has tapped through the warning.
    A comment that needs a chapter is never sent this way."""
    me = C.me()
    x = C.row_by_id(app_tables.comments, comment_id)
    c = x["casting"] if x is not None else None
    if x is None or x["hidden"] or c is None or not Shelf.visible(c) or not Shelf.can_see_book(c["book"], me):
        return C.fail("That comment is gone.")
    if comment_dict(x, me, None, Reading.reached(me, c["book"]))["shield"] == "chapter":
        return C.fail("That comment needs chapter %d. Tell us how far you've read to see it." % int(C.col(x, "chapter", 0)))
    return C.ok(body=x["body"])


@anvil.server.callable(require_user=True)
def get_editor(char_key):
    """Everything the collage editor needs: the character, my collage so far, my photos, the fans' favourites."""
    me = C.require_user()
    ch = _character(char_key)
    if ch is None:
        return C.fail("That character isn't open for casting.")
    c = _mine(me, ch)
    draft = None
    if c is not None:
        draft = {"key": c["key"], "caption": c["caption"] or "", "layout": c["layout"] or "hero", "tone": c["tone"] or "rose",
                 "picks": [Shelf.pick_dict(p) for p in Shelf.picks_of(c)], "chapter": int(C.col(c, "chapter", 0))}
    photos = [Photos.photo_dict(p) for p in app_tables.photos.search(tables.order_by("created", ascending=False), owner=me)
              if (p["kind"] or "portrait") == "portrait" and not p["hidden"]]
    return C.ok(character=dict(Shelf.char_ref(ch), blurb=ch["blurb"] or ""), book=Shelf.book_card(ch["book"]),
                draft=draft, photos=photos, quota=Photos.quota(me), favourites=Shelf.consensus(ch)[:8],
                layouts=list(LAYOUTS), tones=list(TONES), max_picks=MAX_PICKS,
                reading=Reading.state(me, ch["book"]), photo_mode=Photos.mode())


@anvil.server.callable(require_user=True)
def my_castings():
    """My casts page: my collages (hidden ones too), my numbers, and characters still waiting for me."""
    me = C.require_user()
    mine = sorted(app_tables.castings.search(user=me), key=lambda c: c["updated"] or c["created"], reverse=True)
    hearted = Shelf.hearted_ids(me)
    cast_chars = {c["character"].get_id() for c in mine if c["character"] is not None}
    waiting = []
    for b in {c["book"].get_id(): c["book"] for c in mine if c["book"] is not None}.values():
        if (b["status"] or "live") != "live":
            continue
        for ch in Shelf.live_characters(b):
            if ch.get_id() not in cast_chars:
                waiting.append(dict(Shelf.char_ref(ch), book={"key": b["key"], "title": b["title"], "cover": Shelf.photo_key(b["cover"])}))
    swooned = [h["casting"] for h in app_tables.hearts.search(tables.order_by("created", ascending=False), user=me)]
    swooned = [c for c in swooned if Shelf.visible(c)][:12]
    return {"castings": [Shelf.casting_card(c, me, hearted) for c in mine], "waiting": waiting[:12],
            "swooned": [Shelf.casting_card(c, me, hearted) for c in swooned],
            "stats": {"casts": len(mine), "hearts": int(sum(int(c["hearts"] or 0) for c in mine)),
                      "comments": int(sum(Shelf.comment_count(c) for c in mine)),
                      "books": len({c["book"].get_id() for c in mine if c["book"] is not None})},
            "moods": Moods.of_user(me, me), "reading": Reading.shelf(me), "events": Events.of_host(me),
            "quota": Photos.quota(me), "me": {"id": me.get_id(), "bio": me["bio"] or ""}}


# ----------------------------------------------------------------------------------------------- writing
@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_casting(char_key, caption, layout, tone, picks, again=None):
    """Publish or change my collage. again = N: cast again after chapter N, the older collage is kept as "before chapter N".
    The address stays the same and only the newest version counts in the votes."""
    me = C.require_user()
    ch = _character(char_key)
    if ch is None:
        return C.fail("That character isn't open for casting.")
    if not isinstance(picks, list) or not picks:
        return C.fail("Add at least one star to your collage.")
    if len(picks) > MAX_PICKS:
        return C.fail("Up to %d stars per collage. Pick your favourites!" % MAX_PICKS)
    clean, seen = [], set()
    for i, p in enumerate(picks):
        if not isinstance(p, dict):
            return C.fail("Something in the collage didn't look right. Try again.")
        name = C.text(p.get("name"), 60)
        if len(name) < 2:
            return C.fail("Spot %d needs the star's name." % (i + 1))
        key = C.star_key(name)
        if not key:
            return C.fail("\"%s\" doesn't look like a name." % name)
        if key in seen:
            return C.fail("%s is in your collage twice." % name)
        seen.add(key)
        photo = None
        if p.get("photo"):
            photo = Photos.mine(me, p.get("photo"))
            if photo is None or photo["hidden"]:
                return C.fail("The photo for %s is gone. Choose another one." % name)
        clean.append((name, key, photo, C.text(p.get("note"), 140)))
    stars, caption = [x[0] for x in clean], C.text(caption, 280, multiline=True)
    for where, words in [("caption", caption)] + [("note:" + x[1], x[3]) for x in clean]:
        stop = kind_problem(words, stars, ch["book"]) if words else None
        if stop:
            return dict(stop, where=where, text=words)
    chapter = C.whole(again, 1, Reading.LAST) if again not in (None, "") else None
    if again not in (None, "") and chapter is None:
        return C.fail("Which chapter have you read? A number from 1 to %d." % Reading.LAST)
    if C.rate_limited("save_casting", 40, 3600):
        return C.fail("That's a lot of casting for one hour. Take a breather and come back soon.")
    now = C.now()
    c = _mine(me, ch)
    created = c is None
    fields: dict = dict(caption=caption, layout=layout if layout in LAYOUTS else "hero",
                  tone=tone if tone in TONES else "rose", updated=now)
    if c is None:
        c = app_tables.castings.add_row(key=C.token(12), user=me, character=ch, book=ch["book"], hearts=0, hidden=False,
                                        created=now, is_demo=False, **fields)
    else:
        if chapter is not None and chapter <= int(C.col(c, "chapter", 0)):
            return C.fail("Your last cast was made after chapter %d. Pick a later chapter, or fix this one instead." % int(C.col(c, "chapter", 0)))
        before = [Shelf.pick_dict(p) for p in Shelf.picks_of(c)]
        data: dict = {"picks": [{"name": p["name"], "star": p["star"]} for p in before], "chapter": C.col(c, "chapter")}
        if chapter is not None:
            data.update(picks=before, caption=c["caption"] or "", layout=c["layout"], tone=c["tone"])
        if not Moods.keep_version("stars", c, data, chapter) and chapter is not None:
            return C.fail(C.SETTING_UP)
        c.update(**fields)
        for old in app_tables.picks.search(casting=c):
            old.delete()
    for i, (name, key, photo, note) in enumerate(clean):
        app_tables.picks.add_row(casting=c, character=ch, user=me, star_name=name, star_key=key, photo=photo, note=note,
                                 position=i, is_demo=False)
    if chapter is not None:
        C.put(c, chapter=chapter)
        Reading.move_to(me, ch["book"], chapter)
    return C.ok(key=c["key"], created=created, again=chapter)


@anvil.server.callable(require_user=True)
def delete_casting(key):
    me = C.require_user()
    c = _casting(key)
    if c is None:
        return C.ok()
    if c["user"] != me and not C.is_admin(me):
        return C.fail("You can only delete your own collages.")
    delete_casting_row(c)
    return C.ok()


@anvil.server.callable(require_user=True)
@tables.in_transaction
def toggle_heart(key):
    """Swoon over someone's collage (or take the swoon back)."""
    me = C.require_user()
    c = _casting(key)
    if not Shelf.visible(c):
        return C.fail("That collage is gone.")
    if c["user"] == me:
        return C.fail("That's your own collage. Others will swoon over it!")
    h = app_tables.hearts.get(user=me, casting=c)
    if h is None:
        if C.rate_limited("heart", 300, 3600):
            return C.fail("Easy, heartthrob. Try again in a little while.")
        app_tables.hearts.add_row(user=me, casting=c, created=C.now(), is_demo=False)
    else:
        h.delete()
    c["hearts"] = len(app_tables.hearts.search(casting=c))
    return C.ok(hearts=int(c["hearts"]), hearted=h is None)


def add_comment_row(c, user, body, spoiler, chapter):
    """The comment row, with its shield. Without the shield columns a spoiler is refused rather than shown to everyone."""
    x = app_tables.comments.add_row(casting=c, user=user, body=body, created=C.now(), hidden=False, is_demo=False)
    if (spoiler or chapter) and not C.put(x, spoiler=True, **({"chapter": chapter} if chapter else {})):
        x.delete()
        return None
    return x


@anvil.server.callable(require_user=True)
def add_comment(key, body, spoiler=False, chapter=None):
    """Post a comment. chapter = N: only people who have read chapter N get to see it. spoiler without a chapter: behind a tap."""
    me = C.require_user()
    c = _casting(key)
    if not Shelf.visible(c):
        return C.fail("That collage is gone.")
    body = C.text(body, 500, multiline=True)
    if len(body) < 2:
        return C.fail("Write a little more first.")
    if chapter not in (None, "") and C.whole(chapter, 1, Reading.LAST) is None:
        return C.fail("Which chapter does it need? A number from 1 to %d." % Reading.LAST)
    stop = kind_problem(body, [p["star_name"] for p in Shelf.picks_of(c)], c["book"])
    if stop:
        return stop
    if C.rate_limited("comment", 20, 3600):
        return C.fail("You're on fire! Please wait a bit before commenting again.")
    x = add_comment_row(c, me, body, bool(spoiler), C.whole(chapter, 1, Reading.LAST))
    if x is None:
        return C.fail(C.SETTING_UP)
    return C.ok(comment=comment_dict(x, me, c["user"]))


@anvil.server.callable(require_user=True)
def ask_moderator(where, key, body, spoiler=False, chapter=None):
    """The kindness check stopped my words and I think it's wrong: an admin reads exactly this text and decides.
    where: "comment" (key = a collage), "caption" or "note:<star>" (key = the character whose collage I made)."""
    me = C.require_user()
    held = C.opt_table("held_texts")
    if held is None:
        return C.fail(C.SETTING_UP)
    c = m = None
    body = C.text(body, 500, multiline=True)
    if len(body) < 2:
        return C.fail("There's nothing to read yet.")
    if where == "comment":
        c = _casting(key)
        if not Shelf.visible(c):
            return C.fail("That collage is gone.")
    elif where == "caption" or str(where).startswith("note:"):
        ch = _character(key)
        c = _mine(me, ch) if ch is not None else None
        if c is None:
            return C.fail("Publish the collage first (without these words), then ask.")
    elif where == "mood":
        ch = _character(key)
        rows = C.opt_table("moods").search(user=me, character=ch) if ch is not None and C.opt_table("moods") is not None else []
        m = rows[0] if len(rows) else None
        if m is None:
            return C.fail("Publish the cast first (without these words), then ask.")
    else:
        return C.fail("Nothing to send.")
    if len(held.search(user=me, status="open")) >= 5:
        return C.fail("Five of your texts are already waiting. A moderator will get to them.")
    about = c if c is not None else m
    if about is None:
        return C.fail("Nothing to send.")
    stars = [p["star_name"] for p in Shelf.picks_of(c)] if c is not None else [p["star_name"] for p in app_tables.picks.search(character=about["character"])]
    hit = Kindness.check(body, stars, [x["name"] for x in Shelf.live_characters(about["book"])], real=c is not None,
                         extra=C.get_setting("kind_words") or [])
    held.add_row(key=C.token(12), kind=str(where).split(":")[0], user=me, casting=c, mood=m,
                 pick=str(where)[5:65] if str(where).startswith("note:") else "", body=body, reason=(hit or {}).get("words") or "", spoiler=bool(spoiler),
                 chapter=C.whole(chapter, 1, Reading.LAST), status="open", created=C.now())
    return C.ok(message="Sent. A moderator will read it, and it appears if they agree.")


@anvil.server.callable(require_user=True)
def delete_comment(comment_id):
    me = C.require_user()
    x = C.row_by_id(app_tables.comments, comment_id)
    if x is None:
        return C.ok()
    owner = x["casting"]["user"] if x["casting"] is not None else None
    if x["user"] != me and owner != me and not C.is_admin(me):
        return C.fail("You can only delete your own comments, or comments on your collage.")
    for r in app_tables.reports.search(comment=x):
        r.delete()
    x.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def report(kind, target, reason, note=""):
    """Flag a collage, a comment, a mood cast, a voice recording or an event for the admins."""
    me = C.require_user()
    if reason not in REASONS:
        return C.fail("Please choose a reason.")
    if kind == "casting":
        c, x = _casting(target), None
        if c is None:
            return C.fail("That collage is gone.")
        if c["user"] == me:
            return C.fail("That's your own collage: you can edit or delete it instead.")
        dup = app_tables.reports.get(user=me, casting=c, comment=None, status="open")
    elif kind == "comment":
        x = C.row_by_id(app_tables.comments, target)
        if x is None:
            return C.fail("That comment is gone.")
        if x["user"] == me:
            return C.fail("That's your own comment: you can delete it instead.")
        c = x["casting"]
        dup = app_tables.reports.get(user=me, comment=x, status="open")
    elif kind in ("mood", "recording", "event"):
        return _report_new(me, kind, target, reason, note)
    else:
        return C.fail("Nothing to report.")
    if dup is not None:
        return C.ok(message="You already reported this. An admin will look at it.")
    if C.rate_limited("report", 10, 3600):
        return C.fail("Thanks for keeping an eye out! Please wait a bit before sending more reports.")
    app_tables.reports.add_row(user=me, casting=c, comment=x, reason=reason, note=C.text(note, 400, multiline=True),
                               status="open", created=C.now(), is_demo=False)
    return C.ok(message="Thank you. An admin will look at it soon.")


def _report_new(me, kind, target, reason, note):
    """Reports about the things added in New Dawn: one link column each on the reports table."""
    row = C.row_by_key(C.opt_table({"mood": "moods", "recording": "recordings", "event": "events"}[kind]), target)
    if row is None:
        return C.fail("That's gone already.")
    if row["host" if kind == "event" else "user"] == me:
        return C.fail("That's your own: you can delete it instead.")
    if any(r["user"] == me and r["status"] == "open" for r in app_tables.reports.search(**{kind: row})):
        return C.ok(message="You already reported this. An admin will look at it.")
    if C.rate_limited("report", 10, 3600):
        return C.fail("Thanks for keeping an eye out! Please wait a bit before sending more reports.")
    app_tables.reports.add_row(user=me, reason=reason, note=C.text(note, 400, multiline=True), status="open", created=C.now(), is_demo=False, **{kind: row})
    if kind == "event" and reason == "link":
        # Two different people doubt the creator's link: it is switched off until an admin has looked at it.
        doubters = {r["user"].get_id() for r in app_tables.reports.search(event=row, reason="link", status="open") if r["user"] is not None}
        if len(doubters) >= 2 and row["link_state"] != "ok":
            row["link_state"] = "paused"
    return C.ok(message="Thank you. An admin will look at it soon.")
