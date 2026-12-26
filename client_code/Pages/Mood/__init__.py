import random

import anvil.server
from anvil import *

from ._anvil_designer import MoodTemplate
from ... import pc, router, state

SCENE = {"coat": "Coat", "weather": "Weather", "light": "Light", "weapon": "In their hand"}
FACE = {"skin": "Skin", "hair": "Hair", "hair_colour": "Hair colour", "eyes": "Eyes", "brow": "Brows", "mouth": "Mouth", "ears": "Ears",
        "scar": "Scar", "marks": "Marks"}
BOARD = {"colours": "Colours", "textures": "Textures", "objects": "Things"}
VOICE = {"accent": "Accent", "pitch": "Pitch", "tone": "Tone"}
START = {"coat": "cloak", "weather": "snow", "light": "candle", "weapon": "dagger", "voice": {}, "colours": [], "textures": [], "objects": [], "face": None}


class Mood(MoodTemplate):
    """#mood and #mood/<characterKey>: cast a character without anybody's photo. The scene (3D) changes with every tap;
    a drawn face, a moodboard, the voice in words and a few lines if the fan likes. Open to visitors: what they made waits
    in this browser until they have signed in. One mood per fan per character; "cast again" keeps the older one."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self.d = d = anvil.server.call("get_mood_builder", self.key or None)
        n = self.dom_nodes
        if not d.get("ok"):
            pc.show(n["main"], False)
            pc.show(n["missing"], True)
            n["missing_text"].textContent = d.get("error") or "That character isn't here."
            return
        ch, mine, draft = d.get("character"), d.get("mine"), pc.kept("mood")
        self.look, words = pc.loose(dict(START)), ""
        if draft and draft.get("char") in ("", self.key):
            self.look.update(draft.get("look") or {})
            words = draft.get("words") or ""
        elif mine:
            self.look, words = pc.loose(dict(mine["look"])), mine.get("words") or ""
        self.words_box.text = words
        state.set_control_attr(self.words_box, "maxlength", 400)
        self.picks = pc.loose({p: getattr(self, p + "_pick") for p in list(SCENE) + list(FACE) + list(BOARD) + list(VOICE)})
        for group, names in (("scene", SCENE), ("face", FACE), ("board", BOARD), ("voice", VOICE)):
            for part, label in names.items():
                self.picks[part].fill(part, d["options"][group][part], label, 3 if group == "board" else 1, empty=group == "voice",
                                      swatches=part in ("skin", "hair_colour", "eyes"))
                self.picks[part].add_event_handler("x-pick", self._picked)
        self.stage.add_event_handler("x-part", self._tapped)
        pc.loose(n["face_box"]).open = bool(self.look["face"])
        pc.loose(n["board_box"]).open = any(self.look[p] for p in BOARD)
        pc.loose(n["voice_box"]).open = bool(self.look["voice"])
        for name in ("again_fix", "again_new"):
            n[name].addEventListener("change", self._again_changed)
        n["again_chapter"].addEventListener("input", self._again_typed)
        if ch:
            b = d["book"]
            self.title = "Cast " + ch["name"]
            n["title"].textContent = "Your " + ch["name"] if mine else "How do you picture %s?" % ch["name"]
            n["intro"].innerHTML = "%s in <a href=\"%s\">%s</a>. %s" % (pc.esc(ch["role_label"]), router.href("book", b["key"]), pc.esc(b["title"]), pc.esc(ch.get("blurb") or ""))
            pc.show(n["again"], bool(mine))
            pc.show(n["actor_link"], True)
            pc.link(n["actor_link"], router.href("castedit", self.key))
            n["actor_link"].textContent = "Edit my collage of actors" if d.get("has_stars") else "Name an actor instead"
            fans = d["fans"]
            n["fans"].textContent = "%s so far. Most picture: %s." % (state.plural(fans["n"], "fan's mood", "fans' moods"), fans["line"].lower()) if fans["n"] else "Nobody has cast a mood for them yet. Yours would be the first."
        else:
            n["intro"].textContent = "No photo needed: give them a coat, some weather, a light and something to hold. Tap the scene, or use the buttons."
            pc.show(n["who"], True)
            self.book_box.items = [("Choose a book", None)] + [(b["title"], b["key"]) for b in d["books"] if b["characters"]]
            self.char_box.items = [("Choose a character", None)]
            self.save_button.text = "Go on with this mood"
        self._draw()

    # ---- drawing
    def _draw(self):
        k = self.look
        for part in SCENE:
            self.picks[part].value = k[part]
        for part in BOARD:
            self.picks[part].value = k[part]
        for part in VOICE:
            self.picks[part].value = (k["voice"] or {}).get(part)
        for part in FACE:
            self.picks[part].value = (k["face"] or {}).get(part)
        n = self.dom_nodes
        pc.show(n["face_parts"], bool(k["face"]))
        self.face_button.text = "Leave the hood dark" if k["face"] else "Draw a face"
        self.stage.look = k
        self.face_look.look = k
        n["board"].innerHTML = pc.window.PCX.board(pc.js(k))
        n["line"].textContent = self._line()

    def _line(self):
        out = []
        for part in SCENE:
            out += [text for key, text in self.d["options"]["scene"][part] if key == self.look[part]]
        return ", ".join([out[0]] + [x[0].lower() + x[1:] for x in out[1:]])

    def _keep(self):
        pc.keep("mood", {"char": self.key, "look": self.look, "words": self.words_box.text or ""})

    # ---- events
    def _picked(self, **event_args):
        part, value = event_args["part"], event_args["value"]
        if part in VOICE:
            voice = dict(self.look["voice"] or {})
            voice.pop(part, None)
            if value:
                voice[part] = value
            self.look["voice"] = voice
        elif part in FACE:
            self.look["face"] = dict(self.look["face"] or {}, **{part: value})
        else:
            self.look[part] = value
        self._draw()
        self._keep()

    def _tapped(self, **event_args):
        if event_args.get("part") in SCENE:
            self.picks[event_args["part"]].step()

    @handle("dice_button", "click")
    def dice_button_click(self, **event_args):
        for part in SCENE:
            self.look[part] = random.choice(self.d["options"]["scene"][part])[0]
        self._draw()
        self._keep()

    @handle("face_button", "click")
    def face_button_click(self, **event_args):
        if self.look["face"]:
            self.look["face"] = None
        else:
            face = {p: random.choice(self.d["options"]["face"][p])[0] for p in FACE}
            face.update(scar="none", marks="none")
            self.look["face"] = face
        self._draw()
        self._keep()

    @handle("words_box", "lost_focus")
    def words_box_lost_focus(self, **event_args):
        self._keep()

    @handle("book_box", "change")
    def book_box_change(self, **event_args):
        chars = [c for b in self.d["books"] if b["key"] == self.book_box.selected_value for c in b["characters"]]
        self.char_box.items = [("Choose a character", None)] + [(c["name"], c["key"]) for c in chars]

    @handle("char_box", "change")
    def char_box_change(self, **event_args):
        if self.char_box.selected_value:
            self._keep()
            router.go("mood", self.char_box.selected_value)

    def _again_typed(self, event):
        self.dom_nodes["again_new"].checked = True
        self._again_changed(event)

    def _again_changed(self, event):
        self.save_button.text = "Publish the new cast" if self.dom_nodes["again_new"].checked else "Publish this cast"

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        if not self.key:
            if not self.char_box.selected_value:
                state.toast("Who is it? Choose the book and the character first.", "error")
                state.focus(self.book_box)
            return
        self._keep()
        if not pc.need_sign_in("Sign up to publish it. What you made is kept."):
            return
        n, again, words = self.dom_nodes, None, self.words_box.text or ""
        if self.d.get("mine") and n["again_new"].checked:
            again = n["again_chapter"].value
            if not again:
                state.toast("Which chapter have you read? Type the number.", "error")
                n["again_chapter"].focus()
                return
        self.save_button.enabled = False
        try:
            r = pc.ask("save_mood", self.key, self.look, words, again)
            if r and r.get("kind"):
                if not pc.stopped(r, words):
                    state.focus(self.words_box)
                    return
                r = pc.ask("save_mood", self.key, self.look, "", again)
                if r and r.get("ok"):
                    a = state.call("ask_moderator", "mood", self.key, words)
                    if a:
                        state.toast(a["message"], "ok")
            if r and r.get("ok"):
                pc.keep("mood", None)
                pc.hearts()
                state.toast("Your cast is live!" if r["created"] else "Saved", "ok")
                router.go("look", r["key"])
        finally:
            self.save_button.enabled = True
