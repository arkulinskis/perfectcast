"""Pictures and people's rights: the site-wide switch for new photo uploads, and requests to take something down.

    mode "today" (the default until the owner decides): photo uploads work as before; saying where a picture is from is optional
    mode "safe": a new upload must be the member's own picture or a licensed one, with its source and licence
Pictures and collages that exist already are never changed by the switch. A request can be sent without an account; the
sender gets a private page with the answer, so no email has to be sent. This is housekeeping, not legal advice.
"""
import re

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Photos, Shelf

KINDS = {"photo": "A picture", "person": "It's about me", "text": "Words", "voice": "A voice recording", "other": "Something else"}
RELATIONS = {"me": "I'm the person shown or named", "maker": "I made the picture or text", "agent": "I act for them", "other": "Someone else"}


@anvil.server.callable
def get_rules():
    return C.ok(photo_mode=Photos.mode(), kinds=[[k, v] for k, v in KINDS.items()], relations=[[k, v] for k, v in RELATIONS.items()], ready=C.opt_table("takedowns") is not None)


@anvil.server.callable
def request_takedown(kind, target, relation, name, email, statement, true_statement=False):
    t = C.opt_table("takedowns")
    if t is None:
        return C.fail(C.SETTING_UP)
    if kind not in KINDS or relation not in RELATIONS:
        return C.fail("Please choose what it is and who you are.")
    target, name, email = C.text(target, 300), C.text(name, 80), C.text(email, 120)
    statement = C.text(statement, 1000, multiline=True)
    if len(target) < 6:
        return C.fail("Paste the address of the page it's on, so we find it quickly.")
    if len(name) < 2:
        return C.fail("Please tell us your name.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return C.fail("Please give an email address we can answer.")
    if len(statement) < 10:
        return C.fail("Say in a sentence what should go, and why.")
    if true_statement is not True:
        return C.fail("Please confirm that what you wrote is true.")
    if C.rate_limited("takedown", 5, 86400) or len(t.search(status="open", email=email)) >= 10:
        return C.fail("We have your requests and will look at them. Please wait for the answer before sending more.")
    r = t.add_row(key=C.token(20), kind=kind, target=target, name=name, email=email, relation=relation, statement=statement, status="open",
                  answer="", created=C.now())
    return C.ok(key=r["key"])


@anvil.server.callable
def takedown_status(key):
    """The sender's private page: only somebody with the long key sees it, and it shows no name or email."""
    r = C.row_by_key(C.opt_table("takedowns"), key)
    if r is None:
        return C.fail("That request isn't here.")
    return C.ok(status=r["status"], answer=r["answer"] or "", created=C.iso(r["created"]), decided=C.iso(r["decided"]), kind=KINDS.get(r["kind"], ""))


def find(target):
    """The page a request points at -> ("casting" | "mood" | "event" | "", row)."""
    m = re.search(r"#(cast|look|event)/([a-z0-9]{6,40})", str(target or ""))
    if not m:
        return "", None
    row = C.row_by_key(C.opt_table({"cast": "castings", "look": "moods", "event": "events"}[m.group(1)]), m.group(2))
    return ({"cast": "casting", "look": "mood", "event": "event"}[m.group(1)], row) if row is not None else ("", None)


def open_requests(me):
    t = C.opt_table("takedowns")
    out = []
    for r in t.search(tables.order_by("created"), status="open") if t is not None else []:
        kind, row = find(r["target"])
        out.append({"key": r["key"], "kind": KINDS.get(r["kind"], ""), "relation": RELATIONS.get(r["relation"], ""), "target": r["target"], "name": r["name"],
                    "email": r["email"], "statement": r["statement"], "created": C.iso(r["created"]), "found": kind,
                    "cast": Shelf.casting_card(row, me, set()) if kind == "casting" else None})
    return out


@anvil.server.callable(require_user=True)
def admin_set_photo_mode(mode):
    C.require_admin()
    if mode not in Photos.MODES:
        return C.fail("Which mode?")
    C.set_setting("photo_mode", mode)
    from . import Moderation
    Moderation.log("photo_mode", "New photo uploads", "as today" if mode == "today" else "rights-safe only")
    return C.ok(mode=mode)
