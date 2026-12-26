"""Voices: how a character sounds, in words (part of a mood cast) and as a short line members read themselves.

A recording is the member's own voice, reading a line written for PerfectCast or their own words: never the book's text,
never an imitation of an actor, never an artificial voice. Members confirm that and that they are 18 or older. An admin
listens before anybody else can. The sound has no web address: it is sent on request, so deleting it really removes it.
Readers vote for one reading per character (voting again moves the vote).
"""
import base64

import anvil
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Kindness, Looks, Moods, Shelf

MAX_BYTES, MAX_SECONDS = 300 * 1024, 15
# Written for PerfectCast. By role, so that a villain gets a villain's line.
LINES = {
    "heroine": ["You may keep the crown. I only came for the truth.", "If you wanted me quiet, you should have locked the door."],
    "hero": ["I have crossed worse winters than this one to stand here.", "Say the word and I will put the sword down."],
    "love": ["I was told to forget your name. I have tried. It did not work.", "You are shaking. So am I. Let's not tell anyone."],
    "villain": ["Sit down. I have waited a hundred years, and you can wait for tea.", "Mercy is only another debt, little one. I do like being owed."],
    "royal": ["Kneel if you must. I would rather you danced.", "The throne is cold. That is why nobody honest stays on it."],
    "ally": ["I brought rope, bread and very bad news. Which one first?", "I am not brave. I am simply more afraid of missing it."],
    "side": ["I saw everything from the stairs, and I will say so if they ask.", "The door was open. It is never open."],
}


def lines_for(ch):
    return LINES.get(ch["role"] or "side", LINES["side"]) + ["Somebody left the window open, and now the night is listening."]


def summary(ch):
    t = C.opt_table("recordings")
    return {"count": len(t.search(character=ch, status="live")) if t is not None else 0}


def _sound(data_url):
    """data:audio/...;base64,... -> BlobMedia, only what browsers record (WebM, Ogg, MP4) and only when it is short."""
    if not isinstance(data_url, str) or not data_url.startswith("data:audio/") or ";base64," not in data_url or len(data_url) > MAX_BYTES * 4 // 3 + 300:
        return None
    try:
        raw = base64.b64decode(data_url.split(",", 1)[1], validate=True)
    except ValueError:
        return None
    if raw[:4] == b"\x1a\x45\xdf\xa3":
        kind = "audio/webm"
    elif raw[:4] == b"OggS":
        kind = "audio/ogg"
    elif raw[4:8] == b"ftyp":
        kind = "audio/mp4"
    else:
        return None
    return anvil.BlobMedia(kind, raw, name="line") if 500 < len(raw) <= MAX_BYTES else None


def _dict(r, me, votes, mine_vote):
    mine = me is not None and r["user"] == me
    return {"key": r["key"], "user": C.user_ref(r["user"]), "line": r["line"], "seconds": int(r["seconds"] or 0), "voice": Looks.voice_line(r["voice"]),
            "votes": votes.get(r.get_id(), 0), "voted": mine_vote == r.get_id(), "mine": mine, "status": r["status"], "created": C.iso(r["created"]),
            "can_delete": mine or C.is_admin(me)}


@anvil.server.callable
def get_voices(char_key):
    """The voice page of a character: the fans' voice in words, the readings (mine while it waits too), the lines to read."""
    me = C.me()
    ch = Moods._character(char_key)
    if ch is None:
        return C.fail("That character isn't on PerfectCast.")
    t = C.opt_table("recordings")
    rows = [] if t is None else [r for r in t.search(tables.order_by("created", ascending=False), character=ch)
                                 if r["status"] == "live" or (me is not None and r["user"] == me)]
    votes, my_vote = {}, None
    if t is not None:
        for v in app_tables.voice_votes.search(character=ch):
            if v["recording"] is None:
                continue
            rid = v["recording"].get_id()
            votes[rid] = votes.get(rid, 0) + 1
            if me is not None and v["user"] == me:
                my_vote = rid
    out = [_dict(r, me, votes, my_vote) for r in rows]
    out.sort(key=lambda r: (not r["mine"], -r["votes"]))
    fans = Moods.consensus(ch)
    return C.ok(character=dict(Shelf.char_ref(ch), blurb=ch["blurb"] or ""), book=Shelf.book_card(ch["book"], 0), readings=out, lines=lines_for(ch),
                fans={"voice": fans["voice"], "voices": fans["voices"], "look": fans["look"]}, options=Looks.options()["voice"],
                has_mine=any(r["mine"] for r in out), max_seconds=MAX_SECONDS, ready=t is not None)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def add_recording(char_key, sound, seconds, line, voice, own_voice=False, adult=False):
    """My reading of a line. It waits for an admin before anybody else can hear it. A new one replaces my old one."""
    me = C.require_user()
    t = C.opt_table("recordings")
    if t is None:
        return C.fail(C.SETTING_UP)
    ch = Moods._character(char_key)
    if ch is None:
        return C.fail("That character isn't on PerfectCast.")
    if own_voice is not True or adult is not True:
        return C.fail("Please confirm both points: it's your own voice, and you are 18 or older.")
    line = C.text(line, 160)
    if len(line) < 4:
        return C.fail("Which line do you read? Pick one, or type your own words.")
    hit = Kindness.check(line, [], [ch["name"]], real=False, extra=C.get_setting("kind_words") or [])
    if hit:
        return dict(C.fail(hit["message"]), kind=hit)
    length = C.whole(seconds, 1, MAX_SECONDS + 1)
    media = _sound(sound)
    if media is None or length is None:
        return C.fail("The recording should be 1 to %d seconds long. Please try once more." % MAX_SECONDS)
    if C.rate_limited("recording", 12, 3600):
        return C.fail("That's a lot of takes for one hour. Rest your voice and come back soon.")
    for old in t.search(user=me, character=ch):
        delete_row(old)
    r = t.add_row(key=C.token(16), user=me, character=ch, audio=media, seconds=length, line=line, voice=Looks.clean({"voice": voice})["voice"], status="pending",
                  created=C.now(), is_demo=False)
    return C.ok(key=r["key"], message="Thank you! It goes live once an admin has listened.")


@anvil.server.callable
def voice_audio(key):
    """The sound itself, as a data address: live readings for everybody, waiting ones only for their maker and the admins."""
    me = C.me()
    r = C.row_by_key(C.opt_table("recordings"), key)
    if r is None or (r["status"] != "live" and not (C.is_admin(me) or (me is not None and r["user"] == me))):
        return C.fail("That reading is gone.")
    media = r["audio"]
    return C.ok(sound="data:%s;base64,%s" % (media.content_type, base64.b64encode(media.get_bytes()).decode("ascii")))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def vote_voice(key):
    """This is how they sound: my one vote for this character (tapping the same reading again takes it back)."""
    me = C.require_user()
    r = C.row_by_key(C.opt_table("recordings"), key)
    if r is None or r["status"] != "live":
        return C.fail("That reading is gone.")
    if r["user"] == me:
        return C.fail("That's you! Others will vote for it.")
    votes = app_tables.voice_votes
    rows = votes.search(user=me, character=r["character"])
    if len(rows) and rows[0]["recording"] == r:
        rows[0].delete()
        return C.ok(voted=False)
    if len(rows):
        rows[0].update(recording=r, created=C.now())
    else:
        votes.add_row(user=me, character=r["character"], recording=r, created=C.now(), is_demo=False)
    return C.ok(voted=True)


def delete_row(r):
    for v in app_tables.voice_votes.search(recording=r):
        v.delete()
    for x in app_tables.reports.search(recording=r):
        x.delete()
    r.delete()


@anvil.server.callable(require_user=True)
def delete_recording(key):
    me = C.require_user()
    r = C.row_by_key(C.opt_table("recordings"), key)
    if r is None:
        return C.ok()
    if r["user"] != me and not C.is_admin(me):
        return C.fail("You can only delete your own readings.")
    delete_row(r)
    return C.ok()
