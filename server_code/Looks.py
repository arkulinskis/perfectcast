"""The words of a mood cast: what a character can wear, carry and stand under, their voice in words, and the parts of a
drawn face. The browser draws them (theme/assets/pcx.js and pcx-stage.js use the same keys); this is the list the server
accepts and counts. Everything is invented and generic: no part is modelled on a real person.
"""
from . import common as C

SCENE = {  # part -> [(key, label)]: the four choices that make the scene
    "coat": [("cloak", "Hooded cloak"), ("fur", "Fur mantle"), ("armour", "Armour and cape"), ("leather", "Riding leathers"),
             ("silk", "Court silk"), ("feather", "Feathered mantle")],
    "weather": [("stars", "Clear, full of stars"), ("snow", "Snow"), ("rain", "Rain"), ("embers", "Falling embers"),
                ("petals", "Petals on the wind"), ("storm", "Thunderstorm")],
    "light": [("candle", "Candlelight"), ("moon", "Moonlight"), ("dawn", "First light"), ("witch", "Witchlight"), ("ruby", "Blood moon")],
    "weapon": [("dagger", "Dagger"), ("sword", "Longsword"), ("bow", "Bow"), ("staff", "Staff"), ("book", "Forbidden book"),
               ("rose", "Thorned rose"), ("none", "Open hands")],
}
VOICE = {
    "accent": [("courtly", "Clipped and courtly"), ("lilting", "Lilting"), ("northern", "Northern and soft"), ("rolling", "Rolling, from the hills"),
               ("southern", "Warm and southern"), ("coast", "Salt and sea coast"), ("street", "Quick, from the back streets"), ("far", "Far away, hard to place")],
    "pitch": [("low", "Low"), ("husky", "Low and husky"), ("middle", "In the middle"), ("bright", "Bright"), ("high", "High and clear")],
    "tone": [("dry", "Dry"), ("velvet", "Velvet"), ("command", "Used to being obeyed"), ("gentle", "Gentle"), ("amused", "Quietly amused"),
             ("calm", "Dangerously calm"), ("tired", "Tired of everything"), ("breathless", "Breathless")],
}
BOARD = {  # the moodboard: up to three of each
    "colours": [("wine", "Wine"), ("plum", "Plum"), ("midnight", "Midnight"), ("ember", "Ember"), ("gold", "Old gold"), ("frost", "Frost"),
                ("moss", "Moss"), ("bone", "Bone")],
    "textures": [("velvet", "Velvet"), ("fur", "Fur"), ("iron", "Iron"), ("silk", "Silk"), ("leather", "Leather"), ("parchment", "Parchment")],
    "objects": [("crown", "Crown"), ("key", "Key"), ("candle", "Candle"), ("feather", "Feather"), ("ring", "Ring"), ("mirror", "Mirror"),
                ("map", "Map"), ("cup", "Goblet")],
}
FACE = {
    "skin": [(str(i), "Skin tone %d" % (i + 1)) for i in range(10)],
    "hair": [("long", "Long"), ("waves", "Waves"), ("braid", "Braid"), ("curls", "Curls"), ("coils", "Coils"), ("short", "Short"), ("tied", "Tied back"),
             ("shaved", "Shaved")],
    "hair_colour": [("black", "Black"), ("brown", "Brown"), ("auburn", "Auburn"), ("copper", "Copper"), ("honey", "Honey"), ("silver", "Silver"),
                    ("white", "White"), ("violet", "Violet")],
    "eyes": [("brown", "Brown"), ("amber", "Amber"), ("green", "Green"), ("blue", "Blue"), ("grey", "Grey"), ("violet", "Violet"), ("gold", "Gold")],
    "brow": [("soft", "Soft"), ("straight", "Straight"), ("raised", "One raised")],
    "mouth": [("calm", "Calm"), ("smile", "Half a smile"), ("stern", "Stern")],
    "ears": [("round", "Round"), ("pointed", "Pointed"), ("long", "Long and fae")],
    "scar": [("none", "No scar"), ("brow", "Through the brow"), ("cheek", "Across the cheek"), ("lip", "At the lip")],
    "marks": [("none", "Nothing"), ("freckles", "Freckles"), ("rune", "A rune"), ("gold", "Gold dust")],
}
COUNTED = ("coat", "weather", "light", "weapon")
DEFAULT = {"coat": "cloak", "weather": "snow", "light": "candle", "weapon": "dagger"}


def options():
    """Everything the builder shows, as plain lists."""
    def plain(d):
        return {k: [list(x) for x in v] for k, v in d.items()}
    return {"scene": plain(SCENE), "voice": plain(VOICE), "board": plain(BOARD), "face": plain(FACE)}


def _keys(group, part):
    return [k for k, _ in group[part]]


def label(part, key):
    for group in (SCENE, VOICE, BOARD, FACE):
        for k, text in group.get(part, []):
            if k == key:
                return text
    return ""


def clean(raw):
    """A look from the browser -> only known keys and values. Missing scene parts get the default."""
    raw = raw if isinstance(raw, dict) else {}
    out: dict = {p: raw.get(p) if raw.get(p) in _keys(SCENE, p) else DEFAULT[p] for p in SCENE}
    voice: dict = raw.get("voice") or {} if isinstance(raw.get("voice"), dict) else {}
    out["voice"] = {p: voice.get(p) for p in VOICE if voice.get(p) in _keys(VOICE, p)}
    for p in BOARD:
        values: list = raw.get(p) or [] if isinstance(raw.get(p), list) else []
        out[p] = [k for k in _keys(BOARD, p) if k in values][:3]
    face = raw.get("face")
    out["face"] = None
    if isinstance(face, dict):
        out["face"] = {p: face.get(p) if face.get(p) in _keys(FACE, p) else _keys(FACE, p)[0] for p in FACE}
    return out


def scene_line(look):
    """'Hooded cloak, snow, candlelight, dagger'"""
    parts = [label(p, look.get(p)) for p in COUNTED]
    parts = [p for p in parts if p]
    return ", ".join([parts[0]] + [p[0].lower() + p[1:] for p in parts[1:]]) if parts else ""


def voice_line(voice):
    parts = [label(p, (voice or {}).get(p)) for p in ("accent", "pitch", "tone")]
    parts = [p for p in parts if p]
    return ", ".join([parts[0]] + [p[0].lower() + p[1:] for p in parts[1:]]) if parts else ""


def describe(look):
    """A drawn face or scene in words (alt text)."""
    text = scene_line(look)
    f = look.get("face")
    if f:
        text += ". Drawn face: %s %s hair, %s eyes, %s ears" % (label("hair_colour", f["hair_colour"]).lower(), label("hair", f["hair"]).lower(),
                                                             label("eyes", f["eyes"]).lower(), label("ears", f["ears"]).lower())
        if f["scar"] != "none":
            text += ", a scar " + label("scar", f["scar"]).lower()
    return C.text(text, 300)
