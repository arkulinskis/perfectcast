"""An author's own cast. An admin makes an invitation link for one book, the author opens it signed in, and an admin gives
the "Author" mark BY HAND after checking who they are. Until then nothing public changes. The author's casts are the ones
they make themselves in the builder; the page only ever shows what they entered. No author has joined yet: the only one
in the demo belongs to a fictional book and is labelled as an example.
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Shelf


def _invite(key):
    return C.row_by_key(C.opt_table("author_invites"), key)


def of_book(b):
    """The verified author of a book for its page, or None."""
    t = C.opt_table("author_invites")
    for i in t.search(book=b, verified=True) if t is not None else []:
        if i["used_by"] is not None and not i["revoked"]:
            return {"name": i["name"] or C.name_of(i["used_by"]), "id": i["used_by"].get_id(), "demo": bool(i["is_demo"])}
    return None


@anvil.server.callable
def get_invite(key):
    me = C.me()
    i = _invite(key)
    if i is None or i["revoked"] or i["book"] is None:
        return C.fail("This invitation isn't valid any more. Ask for a new link.")
    if i["used_by"] is not None and i["used_by"] != me:
        return C.fail("This invitation has been used. If that wasn't you, ask for a new link.")
    return C.ok(book=Shelf.book_card(i["book"], 0), name=i["name"] or "", accepted=i["used_by"] is not None, verified=bool(i["verified"]),
                characters=[Shelf.char_ref(ch) for ch in Shelf.live_characters(i["book"])] if i["used_by"] is not None else [])


@anvil.server.callable(require_user=True)
@tables.in_transaction
def accept_invite(key):
    me = C.require_user()
    i = _invite(key)
    if i is None or i["revoked"] or (i["used_by"] is not None and i["used_by"] != me):
        return C.fail("This invitation isn't valid any more. Ask for a new link.")
    if i["used_by"] is None:
        i.update(used_by=me, used=C.now())
    return C.ok()


def _admin_dict(i):
    u = i["used_by"]
    return {"key": i["key"], "name": i["name"] or "", "book": i["book"]["title"] if i["book"] is not None else "(deleted book)", "demo": bool(i["is_demo"]),
            "created": C.iso(i["created"]), "used": C.iso(i["used"]), "who": C.name_of(u) if u is not None else "", "email": u["email"] if u is not None else "",
            "verified": bool(i["verified"]), "revoked": bool(i["revoked"])}


@anvil.server.callable(require_user=True)
def admin_authors():
    C.require_admin()
    t = C.opt_table("author_invites")
    books = sorted(app_tables.books.search(status="live"), key=lambda b: b["title"])
    return C.ok(ready=t is not None, invites=[_admin_dict(i) for i in t.search(tables.order_by("created", ascending=False))] if t is not None else [],
                books=[[b["title"], b["key"]] for b in books])


@anvil.server.callable(require_user=True)
def admin_invite_author(book_key, name):
    me = C.require_admin()
    t = C.opt_table("author_invites")
    if t is None:
        return C.fail(C.SETTING_UP)
    b = C.row_by_key(app_tables.books, book_key)
    if b is None:
        return C.fail("Choose the book.")
    name = C.text(name, 80)
    if len(name) < 2:
        return C.fail("Type the author's name as it is on the cover.")
    i = t.add_row(key=C.token(24), book=b, name=name, created_by=me, verified=False, revoked=False, created=C.now(), is_demo=False)
    return C.ok(invite=_admin_dict(i))


@anvil.server.callable(require_user=True)
def admin_author_mark(key, action):
    """verify: give the mark (only after the invitation was accepted). unverify: take it away. revoke: the link stops working too."""
    C.require_admin()
    from . import Moderation
    i = _invite(key)
    if i is None:
        return C.fail("That invitation is gone.")
    if action == "verify":
        if i["used_by"] is None:
            return C.fail("Nobody has accepted this invitation yet.")
        i.update(verified=True, verified_at=C.now(), revoked=False)
    elif action == "unverify":
        i["verified"] = False
    elif action == "revoke":
        i.update(verified=False, revoked=True)
    else:
        return C.fail("Which action?")
    Moderation.log("author_" + action, "%s, %s" % (i["name"], i["book"]["title"] if i["book"] is not None else ""), "")
    return C.ok(invite=_admin_dict(i))
