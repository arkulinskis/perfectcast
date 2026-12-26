"""The examples for mood casts, chapters, events and the author's own cast, on the fictional demo books only.
Loaded with the demo (DemoData.load), or added once to an app that already has the older demo. No example recordings:
a voice is always a real person's. Every row has is_demo=True, and every page says "example" beside a demo book.
"""
import datetime as dt
import random

from anvil.tables import app_tables

from . import common as C
from . import Looks

AUTHOR = ("Mirelle Thorne", "mirelle.demo@example.com", "Fictional author of a fictional series: an example of an author's own cast.")
AUTHOR_BOOK = "A Crown of Ash & Honey"

# character -> the fans' usual scene, the voice, colours, and what a fan (first) and the example author (second) say about them
LOOKS = {
    "Isolde Varre": ("cloak embers candle dagger", "street low dry", "wine ember", "Smoke in her hair, honey on the blade. She counts the exits before she counts the crowns.",
                     "I wrote her with cold hands and a warm pocket: there is always something stolen in it."),
    "Prince Caelan": ("fur embers ruby sword", "courtly husky calm", "ember gold", "All that fur and he is still cold. The embers follow him indoors.",
                      "He was never handsome in my notes. He was tidy, and that worried me more."),
    "Queen Morwenna": ("silk stars witch none", "courtly bright calm", "plum gold", "She doesn't carry a weapon. She walks into the room.", "Pour tea, wait, smile. That was the whole character sheet."),
    "Fennick": ("leather petals dawn book", "street bright amused", "moss gold", "Ink on every finger and two passports in the boot.", ""),
    "Lady Wren Albrecht": ("fur snow dawn none", "northern middle dry", "frost moss", "She is holding the railing. She will deny it.", ""),
    "Lord Tarrik Vael": ("armour storm moon sword", "rolling low tired", "midnight bone", "Nine words a day, and the thunder does the rest.", ""),
    "Seraphine": ("silk snow moon rose", "far high velvet", "bone wine", "The dress is a hundred winters out of fashion.", ""),
    "Captain Ivo Brand": ("armour rain candle sword", "northern low gentle", "midnight moss", "", ""),
    "Queen Nyx Ardent": ("feather stars ruby rose", "far low amused", "wine midnight", "Feathers, a red moon, and four hundred years of patience.", ""),
    "Ronan Hale": ("leather snow moon bow", "rolling husky dry", "bone midnight", "He sleeps sitting up.", ""),
    "Lucian Ardent": ("silk rain ruby book", "courtly middle velvet", "wine plum", "", ""),
    "Pell": ("feather storm moon none", "street high amused", "midnight", "He is a raven. The feathers are his own.", ""),
    "Kira Solenne": ("fur snow moon none", "northern bright breathless", "frost bone", "", ""),
    "Alder Grey": ("fur stars moon none", "rolling low gentle", "frost midnight", "", ""),
    "Alpha Matthias": ("fur storm ruby staff", "rolling low command", "wine bone", "", ""),
    "Juniper": ("leather petals dawn bow", "lilting bright dry", "moss", "", ""),
    "Elowen Frost": ("cloak snow witch staff", "lilting middle gentle", "frost moss", "Snow in both sleeves and an apology ready.", ""),
    "Bram Halloway": ("leather snow candle none", "rolling low gentle", "ember", "", ""),
    "The Winter King": ("feather snow moon staff", "far low calm", "frost bone", "", ""),
    "Mags": ("fur stars candle none", "far low tired", "ember", "A cat in a fur mantle is simply a cat.", ""),
    "Ophelia Darrow": ("silk petals candle dagger", "courtly bright calm", "wine gold", "", ""),
    "Lord Sorin Blackwood": ("cloak rain moon dagger", "street husky tired", "midnight plum", "", ""),
    "Empress Valka": ("armour embers dawn sword", "far middle command", "gold wine", "", ""),
    "Thessaly": ("silk rain candle book", "street bright amused", "plum", "", ""),
    "Mira Ellison": ("cloak stars candle book", "northern bright breathless", "midnight gold", "", ""),
    "Dorian Ashe": ("silk rain candle book", "courtly middle dry", "midnight", "", ""),
    "Headmistress Corvina": ("feather storm witch staff", "courtly low calm", "plum midnight", "", ""),
    "Pip Thackeray": ("leather embers dawn none", "lilting high breathless", "ember", "", ""),
    "Nerys": ("cloak rain dawn dagger", "coast middle dry", "frost", "", ""),
    "Kael of the Deep": ("silk storm witch none", "coast low velvet", "midnight frost", "", ""),
    "The Drowned God": ("armour storm witch staff", "far low command", "moss midnight", "", ""),
}


def _look(rnd, scene, voice, colours, loyal=0.68):
    keys = dict(zip(Looks.COUNTED, scene.split()))
    for part in keys:
        if rnd.random() > loyal:
            keys[part] = rnd.choice([k for k, _ in Looks.SCENE[part]])
    v = dict(zip(("accent", "pitch", "tone"), voice.split()))
    for part in list(v):
        if rnd.random() > loyal:
            v[part] = rnd.choice([k for k, _ in Looks.VOICE[part]])
    return dict(keys, voice=v if rnd.random() < 0.8 else {}, colours=colours.split(), textures=rnd.sample(["velvet", "fur", "iron", "silk", "leather", "parchment"], 2),
                objects=rnd.sample(["crown", "key", "candle", "feather", "ring", "mirror", "map", "cup"], 2))


def _face(rnd):
    return {p: rnd.choice([k for k, _ in rows]) for p, rows in Looks.FACE.items()}


def load():
    """Needs the new tables; without them nothing happens and it is tried again after the schema is accepted."""
    moods, versions = C.opt_table("moods"), C.opt_table("cast_versions")
    if moods is None or versions is None:
        return
    rnd, now = random.Random(20261226), C.now()
    fans = sorted(app_tables.users.search(is_demo=True), key=lambda u: u["email"] or "")
    fans = [f for f in fans if f["email"] != AUTHOR[1]]
    if not fans:
        return
    chars = {ch["name"]: ch for ch in app_tables.characters.search(is_demo=True, status="live") if ch["book"] is not None and ch["book"]["status"] == "live"}
    for name, (scene, voice, colours, words, _) in LOOKS.items():
        ch = chars.get(name)
        if ch is None:
            continue
        lead = ch["position"] in (0, 1)
        for i, fan in enumerate(rnd.sample(fans, len(fans) if lead else min(3, len(fans)))):
            when = now - dt.timedelta(days=rnd.randint(2, 38), hours=rnd.randint(1, 20))
            look = Looks.clean(_look(rnd, scene, voice, colours, 1.0 if i == 0 else 0.68))
            if i == 2:
                look["face"] = _face(rnd)
            again = lead and i == 1
            m = moods.add_row(key=C.token(12), user=fan, character=ch, book=ch["book"], look=look, words=words if i == 0 else "", face=bool(look["face"]),
                              chapter=20 if again else None, hidden=False, created=when, updated=when, is_demo=True)
            if again:  # this fan saw them differently before chapter 20
                start = when - dt.timedelta(days=rnd.randint(8, 30))
                versions.add_row(key=C.token(12), kind="mood", mood=m, user=fan, character=ch, chapter=20, started=start, replaced=when, is_demo=True,
                                 data={"look": Looks.clean(_look(rnd, scene, voice, colours, 0.25)), "words": "", "chapter": None})
                m["created"] = start
    _author(rnd, chars, moods, now)
    _event(chars, fans, now)
    some = [c for c in app_tables.castings.search(is_demo=True) if c["character"] is not None and c["character"]["name"] == "Isolde Varre"]
    if some:
        c = some[0]
        x = app_tables.comments.add_row(casting=c, user=next(f for f in fans if f != c["user"]), hidden=False, is_demo=True, created=now - dt.timedelta(days=1),
                                        body="After the honey cellar in chapter 24 I had to cast her all over again.")
        C.put(x, spoiler=True, chapter=24)
    C.set_setting("demo_nd", "loaded")


def _author(rnd, chars, moods, now):
    invites = C.opt_table("author_invites")
    book = app_tables.books.get(title=AUTHOR_BOOK, is_demo=True)
    if invites is None or book is None:
        return
    name, email, bio = AUTHOR
    u = app_tables.users.get(email=email) or app_tables.users.add_row(email=email, enabled=False)
    u.update(display_name=name, bio=bio, is_demo=True, signed_up=now - dt.timedelta(days=20))
    invites.add_row(key=C.token(24), book=book, name=name, used_by=u, used=now - dt.timedelta(days=19), verified=True, verified_at=now - dt.timedelta(days=18),
                    revoked=False, created=now - dt.timedelta(days=20), is_demo=True)
    for cname, (scene, voice, colours, _, words) in LOOKS.items():
        ch = chars.get(cname)
        if words and ch is not None and ch["book"] == book:
            when = now - dt.timedelta(days=17)
            moods.add_row(key=C.token(12), user=u, character=ch, book=book, look=Looks.clean(_look(rnd, scene, voice, colours, 0.7)), words=words, face=False,
                          chapter=None, hidden=False, created=when, updated=when, is_demo=True)


def _event(chars, fans, now):
    events, votes = C.opt_table("events"), C.opt_table("event_votes")
    a, b = chars.get("Queen Nyx Ardent"), chars.get("Ronan Hale")
    if events is None or a is None or b is None:
        return

    def mood(oid, scene):
        look = dict(zip(Looks.COUNTED, scene.split()))
        return {"id": oid, "label": Looks.scene_line(look), "look": look}
    ballot = [{"id": "q1", "character": a["key"], "name": a["name"], "role": "Heroine", "kind": "mood",
               "options": [mood("a", "feather stars ruby rose"), mood("b", "silk snow candle none"), mood("c", "armour storm moon sword")]},
              {"id": "q2", "character": b["key"], "name": b["name"], "role": "Love interest", "kind": "stars",
               "options": [{"id": "a", "label": "Rafe Okonkwo"}, {"id": "b", "label": "Silas Crane"}, {"id": "c", "label": "Theo Castellane"}]}]
    e = events.add_row(key=C.token(12), book=a["book"], host=fans[0], creator="Marisol reads (example)", title="Who is the Night Queen, really?",
                       intro="An example event on a fictional book: two characters, one vote each, open for two weeks.", link="", link_state="", ballot=ballot,
                       opens=now - dt.timedelta(days=1), closes=now + dt.timedelta(days=14), hidden=False, created=now - dt.timedelta(days=1), is_demo=True)
    for i, f in enumerate(fans[1:]):
        votes.add_row(event=e, user=f, question="q1", option="aabac"[i % 5], created=now - dt.timedelta(hours=i + 1), is_demo=True)
        votes.add_row(event=e, user=f, question="q2", option="abbca"[i % 5], created=now - dt.timedelta(hours=i + 1), is_demo=True)
