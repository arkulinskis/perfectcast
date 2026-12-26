"""How far a member has read, and what that hides. Private: a member's chapter goes to nobody but themselves.

A comment or a cast can carry the chapter it needs. Its words are only SENT to people who have reached that chapter
(or finished the book); everybody else gets "needs chapter 20" and no text at all, so nothing can be read in the page's
source. A spoiler whose chapter nobody knows stays behind a tap: Casting.reveal_comment sends it after the warning.
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C

LAST = 999          # the highest chapter number anybody can type
FINISHED = 100000   # reached(): this member has finished the book


def _row(me, book):
    t = C.opt_table("reading")
    if t is None or me is None or book is None:
        return None
    rows = t.search(user=me, book=book)
    return rows[0] if len(rows) else None


def reached(me, book):
    """The chapter this member has reached: 0 for visitors and people who haven't said."""
    r = _row(me, book)
    if r is None:
        return 0
    return FINISHED if r["finished"] else int(r["chapter"] or 0)


def hides(chapter, spoiler, far):
    """"" (send the words), "chapter" (needs a later chapter) or "unknown" (a spoiler, nobody knows from where)."""
    if chapter:
        return "" if far >= chapter else "chapter"
    return "unknown" if spoiler and far < FINISHED else ""


def state(me, book):
    r = _row(me, book)
    return {"chapter": int(r["chapter"] or 0) if r is not None else 0, "finished": bool(r and r["finished"]),
            "want": bool(r and r["want"]), "known": r is not None and bool(r["chapter"] or r["finished"])}


def move_to(me, book, chapter):
    """At least this chapter (casting or commenting "after chapter 20" says you have read it). Call inside a transaction."""
    t = C.opt_table("reading")
    if t is None or not chapter:
        return
    r = _row(me, book)
    if r is None:
        t.add_row(user=me, book=book, chapter=chapter, finished=False, want=False, updated=C.now(), is_demo=False)
    elif not r["finished"] and int(r["chapter"] or 0) < chapter:
        r.update(chapter=chapter, updated=C.now())


@anvil.server.callable(require_user=True)
@tables.in_transaction
def set_reading(book_key, chapter=None, finished=False, want=None):
    """My own place in a book. chapter 0 = not started. want: my "want to read" mark (None = leave it)."""
    me = C.require_user()
    t = C.opt_table("reading")
    if t is None:
        return C.fail(C.SETTING_UP)
    b = C.row_by_key(app_tables.books, book_key)
    if b is None or (b["status"] or "live") != "live":
        return C.fail("That book isn't on PerfectCast.")
    fields: dict = {"updated": C.now()}
    if want is None or chapter is not None or finished:
        n = 0 if chapter in (None, "") else C.whole(chapter, 0, LAST)
        if n is None:
            return C.fail("A chapter is a number from 1 to %d." % LAST)
        fields.update(chapter=n, finished=bool(finished))
        if n or finished:
            fields["want"] = False
    if want is not None:
        fields["want"] = bool(want)
    r = _row(me, b)
    if r is None:
        r = t.add_row(user=me, book=b, chapter=0, finished=False, want=False, is_demo=False, updated=C.now())
    r.update(**fields)
    return C.ok(reading=state(me, b))


def shelf(me):
    """My casts page: the books I want to read, am reading and have finished (only ever sent to me)."""
    t = C.opt_table("reading")
    if t is None:
        return []
    out = []
    for r in t.search(tables.order_by("updated", ascending=False), user=me):
        b = r["book"]
        if b is None or (b["status"] or "live") != "live" or not (r["chapter"] or r["finished"] or r["want"]):
            continue
        out.append(dict(state(me, b), book={"key": b["key"], "title": b["title"], "author": b["author"] or ""}))
    return out[:40]
