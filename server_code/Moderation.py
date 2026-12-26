"""One queue for everything a moderator decides, one tap per decision, and a log of who decided what.

    admin_moderation() -> items [{type, id, title, text, by, created, link, sound, actions: [[action, label, style]]}], log
Types: "text" (words the kindness check stopped, their writer asked us to read them), "voice" (a new recording),
"takedown" (a request from somebody outside) and "report" (a member's report of a mood, a recording or an event;
reports of collages and comments stay in the Reports tab and are logged from there too).
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Casting, Events, Looks, Moods, Rights, Shelf, Voices


def log(action, about, detail=""):
    t = C.opt_table("mod_log")
    if t is not None:
        t.add_row(admin=C.me(), action=C.text(action, 40), about=C.text(about, 200), detail=C.text(detail, 300), created=C.now())


def _name(user):
    return C.user_ref(user)["name"]


def _texts():
    t = C.opt_table("held_texts")
    out = []
    for h in t.search(tables.order_by("created"), status="open") if t is not None else []:
        c, m = h["casting"], C.col(h, "mood")
        what = {"mood": "Words about a character", "comment": "A comment", "caption": "A caption", "note": "A note about a star"}.get(h["kind"], "Words")
        shield = " (spoils chapter %d)" % int(h["chapter"]) if h["chapter"] else " (marked as a spoiler)" if h["spoiler"] else ""
        out.append({"type": "text", "id": h["key"], "title": what + " the kindness check stopped" + shield, "text": h["body"],
                    "why": "Stopped at \"%s\"" % h["reason"] if h["reason"] else "", "by": _name(h["user"]), "created": C.iso(h["created"]),
                    "link": "#cast/" + c["key"] if c is not None else "#look/" + m["key"] if m is not None else "", "actions": [["yes", "It's kind, post it", "primary"], ["no", "Leave it out", ""]]})
    return out


def _voices():
    t = C.opt_table("recordings")
    return [{"type": "voice", "id": r["key"], "title": "A reading for " + r["character"]["name"], "text": r["line"], "why": Looks.voice_line(r["voice"]),
             "by": _name(r["user"]), "created": C.iso(r["created"]), "link": "#voices/" + r["character"]["key"], "sound": r["key"],
             "actions": [["yes", "Put it live", "primary"], ["no", "Delete it", "danger"]]}
            for r in (t.search(tables.order_by("created"), status="pending") if t is not None else []) if r["character"] is not None]


def _takedowns(me):
    out = []
    for r in Rights.open_requests(me):
        found = {"casting": "the collage", "mood": "the cast", "event": "the event"}.get(r["found"], "")
        actions = [["yes", "Hide " + found, "primary"]] if found else []
        if r["found"] == "casting" and any(p.get("photo") for p in (r["cast"] or {}).get("picks") or []):
            actions.insert(0, ["photos", "Hide its pictures", "primary"])
        out.append({"type": "takedown", "id": r["key"], "title": "Please take this down: " + r["kind"], "text": r["statement"],
                    "why": "%s, %s. %s" % (r["name"], r["email"], r["relation"]), "by": r["name"], "created": r["created"], "link": r["target"] if r["target"].startswith("https://") or r["target"].startswith("#") else "",
                    "where": r["target"], "actions": actions + [["done", "Handled by hand", ""], ["no", "Turn it down", ""]]})
    return out


def _reports():
    out = []
    for r in app_tables.reports.search(tables.order_by("created"), status="open"):
        m, v, e = C.col(r, "mood"), C.col(r, "recording"), C.col(r, "event")
        if m is not None:
            x = {"title": "Reported cast of " + m["character"]["name"], "text": m["words"] or Looks.scene_line(Looks.clean(m["look"])), "link": "#look/" + m["key"],
                 "actions": [["ok", "Nothing wrong", ""], ["hide", "Hide it", "danger"]]}
        elif v is not None:
            x = {"title": "Reported reading for " + v["character"]["name"], "text": v["line"], "link": "#voices/" + v["character"]["key"], "sound": v["key"],
                 "actions": [["ok", "Nothing wrong", ""], ["hide", "Delete it", "danger"]]}
        elif e is not None:
            x = {"title": "Reported event: " + e["title"], "text": "%s\nBy: %s\nLink: %s" % (e["intro"] or "", e["creator"], e["link"] or "none"), "link": "#event/" + e["key"],
                 "actions": [["ok", "Nothing wrong", ""]] + ([["link", "Remove the link", "primary"]] if e["link"] else []) + [["hide", "Hide the event", "danger"]]}
        else:
            continue  # collages and comments: the Reports tab
        x.update(type="report", id=r.get_id(), why="%s. %s" % (Casting.REASONS.get(r["reason"], r["reason"]), r["note"] or ""), by=_name(r["user"]), created=C.iso(r["created"]))
        out.append(x)
    return out


def count(me):
    n = len(Rights.open_requests(me)) + len(_reports())
    for table, status in (("held_texts", "open"), ("recordings", "pending")):
        t = C.opt_table(table)
        n += len(t.search(status=status)) if t is not None else 0
    return n


@anvil.server.callable(require_user=True)
def admin_moderation():
    me = C.require_admin()
    t = C.opt_table("mod_log")
    rows = t.search(tables.order_by("created", ascending=False))[:40] if t is not None else []
    return C.ok(items=_takedowns(me) + _reports() + _texts() + _voices(), words=C.get_setting("kind_words") or [], photo_mode=Rights.Photos.mode(),
                log=[{"who": _name(x["admin"]), "action": x["action"], "about": x["about"] or "", "detail": x["detail"] or "", "created": C.iso(x["created"])} for x in rows])


@anvil.server.callable(require_user=True)
@tables.in_transaction
def mod_decide(kind, item_id, action):
    """One tap in the queue. Every decision is logged. Deciding twice (two admins at once) changes nothing the second time."""
    C.require_admin()
    done = C.ok(message="Somebody already decided this one.")
    if kind == "text":
        h = C.row_by_key(C.opt_table("held_texts"), item_id)
        if h is None or h["status"] != "open":
            return done
        h.update(status="posted" if action == "yes" else "declined", decided=C.now())
        c, m = h["casting"], C.col(h, "mood")
        if action == "yes" and m is not None:
            m["words"] = h["body"][:400]
        elif action == "yes" and c is not None:
            if h["kind"] == "comment":
                if Casting.add_comment_row(c, h["user"], h["body"], bool(h["spoiler"]), int(h["chapter"]) if h["chapter"] else None) is None:
                    return C.fail(C.SETTING_UP)
            elif h["kind"] == "caption":
                c["caption"] = h["body"][:280]
            else:
                for p in app_tables.picks.search(casting=c, star_key=h["pick"]):
                    p["note"] = h["body"][:140]
        log("text_" + ("posted" if action == "yes" else "declined"), h["body"], "stopped at: " + (h["reason"] or ""))
        return C.ok(message="Posted" if action == "yes" else "Left out")
    if kind == "voice":
        r = C.row_by_key(C.opt_table("recordings"), item_id)
        if r is None or r["status"] != "pending":
            return done
        log("voice_" + ("live" if action == "yes" else "deleted"), r["line"], r["character"]["name"] if r["character"] is not None else "")
        if action == "yes":
            r["status"] = "live"
        else:
            Voices.delete_row(r)
        return C.ok(message="It's live" if action == "yes" else "Deleted")
    if kind == "takedown":
        r = C.row_by_key(C.opt_table("takedowns"), item_id)
        if r is None or r["status"] != "open":
            return done
        what, row = Rights.find(r["target"])
        if action == "photos" and what == "casting":
            for p in app_tables.picks.search(casting=row):
                if p["photo"] is not None:
                    p["photo"]["hidden"] = True
            answer = "The pictures have been taken down."
        elif action == "yes" and row is not None:
            row["hidden"] = True
            answer = "It has been taken down."
        elif action == "done":
            answer = "We looked at it and dealt with it."
        elif action == "no":
            answer = "We looked at it and left it up. Write to us if you'd like to know why."
        else:
            return C.fail("That isn't possible for this request.")
        r.update(status="declined" if action == "no" else "done", answer=answer, decided=C.now())
        log("takedown_" + action, r["target"], r["statement"])
        return C.ok(message="Answered: " + answer)
    if kind == "report":
        r = C.row_by_id(app_tables.reports, item_id)
        if r is None or r["status"] != "open":
            return done
        col = next((k for k in ("mood", "recording", "event") if C.col(r, k) is not None), None)
        if col is None:
            return C.fail("Decide this one in the Reports tab.")
        row = r[col]
        for o in app_tables.reports.search(status="open", **{col: row}):
            o["status"] = "done"
        if col == "event" and action in ("ok", "link"):
            row["link_state"] = "ok" if action == "ok" else "removed"
        elif action == "hide":
            if col == "recording":
                log("report_hide", row["line"], "recording deleted")
                Voices.delete_row(row)
                return C.ok(message="Deleted")
            row["hidden"] = True
        elif action != "ok":
            return C.fail("Which decision?")
        log("report_" + action, row["title"] if col == "event" else row["line"] if col == "recording" else Looks.scene_line(Looks.clean(row["look"])), col)
        return C.ok(message="Done")
    return C.fail("Nothing to decide.")


@anvil.server.callable(require_user=True)
def admin_kind_words(words):
    """Words this site never posts, on top of the built-in rules. One per line."""
    C.require_admin()
    clean = []
    for w in str(words or "")[:4000].split("\n"):
        w = C.text(w, 40).lower()
        if len(w) >= 3 and w not in clean:
            clean.append(w)
    C.set_setting("kind_words", clean[:200])
    log("kind_words", "%d words" % len(clean), "")
    return C.ok(words=clean[:200])


def delete_character(ch):
    """Everything New Dawn hangs on a character (Books.delete_character_row calls this)."""
    for name, delete in (("moods", Moods.delete_row), ("recordings", Voices.delete_row)):
        t = C.opt_table(name)
        for r in t.search(character=ch) if t is not None else []:
            delete(r)
    for name in ("cast_versions", "voice_votes"):
        t = C.opt_table(name)
        for r in t.search(character=ch) if t is not None else []:
            r.delete()


def delete_book(b):
    t = C.opt_table("events")
    for e in t.search(book=b) if t is not None else []:
        Events.delete_row(e)
    for name in ("reading", "author_invites"):
        t = C.opt_table(name)
        for r in t.search(book=b) if t is not None else []:
            r.delete()
