"""Creator events: one member opens a vote on the cast of one book, with a closing date and one link to share.

    ballot = [{"id": "q1", "character": key, "name": "Isolde Varre", "kind": "stars" | "mood", "options": [{"id": "a", "label", "look"?}]}]

A question is about actors (names as text, no pictures) or about moods, never both, so the two kinds of vote can't mix.
Fair on purpose: one vote per account and question, changeable until it closes; the closing time is checked here, not in
the browser; nobody sees the count of a question before voting on it; the result says how many votes came from accounts
made while the event was open. The creator's name is what they typed, and the page says that nobody checked it.
"""
import datetime as dt
import re

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Kindness, Looks, Shelf

MAX_QUESTIONS, MAX_OPTIONS, MAX_OPEN, MAX_DAYS = 8, 6, 5, 60


def _event(key):
    return C.row_by_key(C.opt_table("events"), key)


def is_open(e):
    return e["closes"] is not None and e["closes"] > C.now()


def clean_link(url):
    """https only, a normal host name, no user:password@, no port: "" means none, None means not acceptable."""
    url = C.text(url, 300)
    if not url:
        return ""
    return url if re.fullmatch(r"https://(?:[a-z0-9-]+\.)+[a-z]{2,24}(?:[/?#][^\s<>\"'\\]*)?", url, re.I) else None


def _tally(e):
    """question -> option -> votes, plus the number of voters and how many joined after the event opened."""
    out, voters, fresh = {}, set(), set()
    for v in app_tables.event_votes.search(event=e):
        if v["user"] is None:
            continue
        out.setdefault(v["question"], {}).setdefault(v["option"], 0)
        out[v["question"]][v["option"]] += 1
        uid = v["user"].get_id()
        voters.add(uid)
        if v["user"]["signed_up"] is not None and v["user"]["signed_up"] > e["opens"]:
            fresh.add(uid)
    return out, len(voters), len(fresh)


def brief(e):
    b = e["book"]
    return {"key": e["key"], "title": e["title"], "creator": e["creator"], "closes": C.iso(e["closes"]), "open": is_open(e), "demo": bool(e["is_demo"]),
            "hidden": bool(e["hidden"]), "book": {"key": b["key"], "title": b["title"]} if b is not None else None}


def of_book(b):
    """The book page: events still open, and those that closed in the last month."""
    t = C.opt_table("events")
    if t is None:
        return []
    rows = [e for e in t.search(book=b) if not e["hidden"] and e["closes"] > C.now() - dt.timedelta(days=30)]
    rows.sort(key=lambda e: e["closes"])
    return [brief(e) for e in rows if is_open(e)][:6] + [brief(e) for e in rows if not is_open(e)][-2:]


@anvil.server.callable
def get_event(key):
    """The event page for anybody with the link. Counts are sent per question once this member has voted on it, or when it's closed."""
    me = C.me()
    e = _event(key)
    if e is None or (e["hidden"] and not (C.is_admin(me) or (me is not None and e["host"] == me))) or not Shelf.can_see_book(e["book"], me):
        return C.fail("This event isn't here (any more).")
    b, closed = e["book"], not is_open(e)
    mine = {v["question"]: v["option"] for v in app_tables.event_votes.search(event=e, user=me)} if me is not None else {}
    tally, voters, fresh = _tally(e)
    questions = []
    for q in e["ballot"] or []:
        counts, total = tally.get(q["id"], {}), sum(tally.get(q["id"], {}).values())
        show = closed or q["id"] in mine
        options = [dict(o, votes=counts.get(o["id"], 0) if show else None, pct=int(round(100.0 * counts.get(o["id"], 0) / total)) if show and total else 0 if show else None,
                        mine=mine.get(q["id"]) == o["id"]) for o in q["options"]]
        best = max([o["votes"] or 0 for o in options] or [0])
        for o in options:
            o["wins"] = bool(closed and best and o["votes"] == best)
        questions.append(dict(q, options=options, total=total if show else None, show=show))
    host = me is not None and e["host"] == me
    link = e["link"] or ""
    return C.ok(event=dict(brief(e), intro=e["intro"] or "", link=link if e["link_state"] != "paused" and e["link_state"] != "removed" else "",
                           link_paused=bool(link) and e["link_state"] == "paused", opens=C.iso(e["opens"]), host=host, can_close=host or C.is_admin(me)),
                book=Shelf.book_card(b, 0), questions=questions, voters=voters, new_accounts=fresh, voted=bool(mine))


@anvil.server.callable(require_user=True)
def event_draft(book_key):
    """What a creator can put on the ballot: the characters, the actors fans named and the moods they made (names and drawings only)."""
    from . import Moods
    me = C.require_user()
    b = C.row_by_key(app_tables.books, book_key)
    if b is None or (b["status"] or "live") != "live":
        return C.fail("That book isn't on PerfectCast.")
    if C.opt_table("events") is None:
        return C.fail(C.SETTING_UP)
    chars = []
    for ch in Shelf.live_characters(b):
        looks, seen = [], set()
        for m in Moods.visible_moods(ch):
            look = Looks.clean(m["look"])
            line = Looks.scene_line(look)
            if line not in seen:
                seen.add(line)
                looks.append({"look": {k: look[k] for k in Looks.COUNTED}, "label": line})
        chars.append(dict(Shelf.char_ref(ch), stars=[s["name"] for s in Shelf.consensus(ch)[:MAX_OPTIONS]], moods=looks[:MAX_OPTIONS]))
    return C.ok(book=Shelf.book_card(b, 0), characters=chars, options=Looks.options()["scene"], name=C.name_of(me) if me["display_name"] else "",
                max_options=MAX_OPTIONS, max_days=MAX_DAYS)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def create_event(book_key, data):
    me = C.require_user()
    t = C.opt_table("events")
    if t is None:
        return C.fail(C.SETTING_UP)
    b = C.row_by_key(app_tables.books, book_key)
    if b is None or (b["status"] or "live") != "live":
        return C.fail("That book isn't on PerfectCast.")
    if not isinstance(data, dict):
        return C.fail("Something in the form didn't look right.")
    creator, title, intro = C.text(data.get("creator"), 60), C.text(data.get("title"), 90), C.text(data.get("intro"), 400, multiline=True)
    if len(creator) < 2 or "@" in creator[1:]:
        return C.fail("Which name should your followers see? (Not an email address.)")
    if len(title) < 4:
        return C.fail("Give the event a title.")
    link = clean_link(data.get("link"))
    if link is None:
        return C.fail("The link has to start with https:// and lead to an ordinary web page.")
    try:
        closes = dt.datetime.fromisoformat(str(data.get("closes")).replace("Z", "+00:00"))
    except ValueError:
        return C.fail("When does the vote close?")
    if closes.tzinfo is None:
        return C.fail("When does the vote close?")
    now = C.now()
    if closes < now + dt.timedelta(hours=1):
        return C.fail("The vote has to stay open for at least an hour.")
    if closes > now + dt.timedelta(days=MAX_DAYS):
        return C.fail("The vote can stay open for up to %d days." % MAX_DAYS)
    ballot: list = []
    for raw in data.get("ballot") if isinstance(data.get("ballot"), list) else []:
        ch = C.row_by_key(app_tables.characters, raw.get("character")) if isinstance(raw, dict) else None
        if ch is None or ch["book"] != b or (ch["status"] or "live") != "live":
            return C.fail("One of the characters isn't in this book any more.")
        kind = "mood" if raw.get("kind") == "mood" else "stars"
        options, seen = [], set()
        for o in raw.get("options") if isinstance(raw.get("options"), list) else []:
            if not isinstance(o, dict):
                continue
            if kind == "mood":
                look = {k: v for k, v in Looks.clean(o.get("look")).items() if k in Looks.COUNTED}
                label, extra = Looks.scene_line(look), {"look": look}
            else:
                label, extra = C.text(o.get("label"), 60), {}
            if len(label) < 2 or label.lower() in seen:
                continue
            seen.add(label.lower())
            options.append(dict(extra, id="abcdefgh"[len(options)], label=label))
            if len(options) == MAX_OPTIONS:
                break
        if len(options) < 2:
            return C.fail("%s needs at least two different choices." % ch["name"])
        ballot.append({"id": "q%d" % (len(ballot) + 1), "character": ch["key"], "name": ch["name"], "role": Shelf.role_label(ch["role"]), "kind": kind, "options": options})
    if not ballot:
        return C.fail("Pick at least one character to vote on.")
    if len(ballot) > MAX_QUESTIONS or len({q["character"] + q["kind"] for q in ballot}) < len(ballot):
        return C.fail("Up to %d characters, each one once." % MAX_QUESTIONS)
    names = [q["name"] for q in ballot]
    for words in [title, intro] + [o["label"] for q in ballot for o in q["options"] if q["kind"] == "stars"]:
        hit = Kindness.check(words, [], names, extra=C.get_setting("kind_words") or [])
        if hit:
            return dict(C.fail(hit["message"]), kind=hit)
    if not C.is_admin(me) and len([e for e in t.search(host=me) if is_open(e)]) >= MAX_OPEN:
        return C.fail("You already have %d open events. Close one first." % MAX_OPEN)
    e = t.add_row(key=C.token(12), book=b, host=me, creator=creator, title=title, intro=intro, link=link, link_state="", ballot=ballot, opens=now,
                  closes=closes, hidden=False, created=now, is_demo=False)
    return C.ok(key=e["key"])


@anvil.server.callable(require_user=True)
@tables.in_transaction
def vote_event(key, choices):
    """choices: {question id: option id}. One vote per account and question; voting again changes it."""
    me = C.require_user()
    e = _event(key)
    if e is None or e["hidden"]:
        return C.fail("This event isn't here (any more).")
    if not is_open(e):
        return C.fail("The vote has closed. Here's the result.")
    if not isinstance(choices, dict) or not choices:
        return C.fail("Pick somebody first.")
    ballot = {q["id"]: {o["id"] for o in q["options"]} for q in e["ballot"] or []}
    picks = {q: o for q, o in choices.items() if q in ballot and isinstance(o, str) and o in ballot[q]}
    if len(picks) != len(choices):
        return C.fail("That choice isn't on the ballot.")
    if C.rate_limited("event_vote", 200, 3600):
        return C.fail("That's a lot of voting. Take a little break and come back.")
    votes = app_tables.event_votes
    for q, o in picks.items():
        rows = votes.search(event=e, user=me, question=q)
        if len(rows):
            rows[0].update(option=o, created=C.now())
        else:
            votes.add_row(event=e, user=me, question=q, option=o, created=C.now(), is_demo=False)
    return C.ok()


@anvil.server.callable(require_user=True)
def close_event(key):
    """The creator ends the vote now (the result opens for everybody)."""
    me = C.require_user()
    e = _event(key)
    if e is None or not (e["host"] == me or C.is_admin(me)):
        return C.fail("Only the person who opened this event can close it.")
    if is_open(e):
        e["closes"] = C.now()
    return C.ok()


def delete_row(e):
    for r in app_tables.event_votes.search(event=e):
        r.delete()
    for r in app_tables.reports.search(event=e):
        r.delete()
    e.delete()


@anvil.server.callable(require_user=True)
def delete_event(key):
    me = C.require_user()
    e = _event(key)
    if e is None:
        return C.ok()
    if not (e["host"] == me or C.is_admin(me)):
        return C.fail("Only the person who opened this event can delete it.")
    delete_row(e)
    return C.ok()


def of_host(me):
    t = C.opt_table("events")
    if t is None:
        return []
    return [brief(e) for e in t.search(tables.order_by("closes", ascending=False), host=me)][:20]
