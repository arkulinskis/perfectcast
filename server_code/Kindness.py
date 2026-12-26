"""Kindness rules: a comment about a REAL person's body, age, ethnicity or private relationships is stopped before it
is posted, with a kind explanation and two ways out: write it differently, or ask a moderator to read it.

A word list alone makes silly mistakes, so a sentence is only stopped when both are true:
  1. it judges one of those four things ("too old", "gained weight", "is dating"), not just uses a word ("a slim chance");
  2. it seems to be about the actor, not the character. Naming the character ("Isolde is too old for that") makes it
     about the book, and characters may be described freely.
It is deliberately careful rather than clever: when it is wrong, "Ask a moderator" sends the exact text to an admin.
Admins can add words of their own (Admin, Moderate): those are always stopped.

    check(text, stars=[...], characters=[...], real=True, extra=[...]) -> None or {"topic", "words", "message", "tip"}
real=False: the page is about a character only (a mood), so a bare "she" means the character.
"""
import re
import unicodedata

TOPICS = {
    "body": "bodies and looks",
    "age": "age",
    "origin": "ethnicity or skin colour",
    "private": "private relationships",
}
MESSAGE = "This reads like a remark about a real person's %s. We don't post those here, even when they're meant well."
TIP = ("Say what they'd bring to the role instead (\"that dry humour is exactly the prince\"). "
       "Talking about the character? Use the character's name and it goes through.")

_TOO = r"(?:(?:is|was|are|were|looks?|looking|seems?|gotten|got|being|s|re|m) +(?:just |also |really |very |soo? |too |way too |far too |a bit |kind of |kinda |pretty |not |all |honestly )*|(?:way |far |much |bit |just )?(?:too|soo?) +|not +)"
_END = r"(?= *(?:$|[.,!?;:)]| for| to| now| and| but| as| here| in| at| lol| honestly| imo| these| anymore| though| tbh))"
_BODY = r"(?:fat|obese|overweight|underweight|skinny|scrawny|chubby|chunky|flabby|ugly|hideous|anorexic|bony|busty|flat chested|thick|curvy|short|bald|unattractive|plain looking|saggy|slim|thin|heavy|big|small|muscly|tiny|gross looking)"
_PART = r"(?:nose|forehead|chin|teeth|thighs?|belly|stomach|tummy|hips|boobs?|breasts?|tits|chest|butt|bum|ass|arse|legs|face|skin|body|figure|jaw|jawline|ears|lips|arms|hairline|eyebrows?)"
_JUDGE = r"(?:huge|enormous|big|fat|ugly|saggy|flat|weird|gross|crooked|hideous|disgusting|wrinkly|wrinkled|fake|botched|awful|horrible|massive|tiny|bad|strange)"
_GROUP = r"(?:black|white|brown|asian|latina|latino|hispanic|arab|indian|african|european|jewish|chinese|korean|japanese|mexican|native|middle eastern|mixed|ethnic|pale|dark|light skinned|dark skinned|foreign)"

RULES = [
    ("body", _TOO + _BODY + _END),
    ("body", r"\b(?:fat|ugly|obese|skinny|chubby|bald) +(?:guy|girl|man|woman|actor|actress|pig|cow|dude|chick|lady|boy)\b"),
    ("body", r"\b" + _JUDGE + r" +" + _PART + r"\b"),
    ("body", r"\b" + _PART + r" +(?:is|are|looks?|s) +(?:\w+ +){0,2}" + _JUDGE + r"\b"),
    ("body", r"\b(?:lose|loose|losing|lost|gain|gained|gaining|put on|drop) +(?:some |a few |a lot of |so much |the )*(?:weight|pounds|kilos|lbs)\b"),
    ("body", r"\b(?:nose job|boob job|botox|plastic surgery|cosmetic surgery|lip fillers?|fillers|eating disorder|dad bod|beer belly|cellulite)\b"),
    ("body", r"\b(?:his|her|their|those|dat|nice|great|hot) +(?:boobs?|tits|breasts?|butt|bum|ass|arse|cleavage|bulge)\b"),
    ("age", _TOO + r"(?:old|young|ancient|aged|wrinkly|wrinkled|elderly|past it)" + _END),
    ("age", r"\b(?:past (?:his|her|their) prime|over the hill|old hag|(?:looks?|acts?) (?:his|her|their|like (?:a|my|someone s)) (?:age|grandpa|grandma|dad|mom|mum|granny)|aged (?:badly|terribly|like milk|poorly))\b"),
    ("age", r"\b(?:he|she|they|who) *(?:is|s|are|re|looks|must be|turned)? +(?:like |almost |nearly |already |over |pushing |only |about |at least )*(?:1[89]|[2-9]\d)(?: +years? +old| +yo| +y o)?(?= *(?:$|[.,!?;:)]| and| but| now| lol| already))"),
    ("age", r"\b(?:older|younger) than (?:he|she|they|him|her|the character|the role)\b"),
    ("origin", r"\b(?:too|not|isn t|isnt|aren t|wrong|so|only cast because) +(?:even |really |actually |that |very |he is |she is |he s |she s )*" + _GROUP + r"\b(?: enough)?"),
    ("origin", r"\b(?:wrong|right|different) +(?:race|ethnicity|skin colou?r|skin tone|nationality)\b"),
    ("origin", r"\b(?:his|her|their) +(?:race|ethnicity|skin colou?r|skin tone|nationality)\b"),
    ("origin", r"\b(?:diversity hire|woke casting|forced diversity|go back to (?:your|his|her|their) (?:own )?country)\b"),
    ("private", r"\b(?:is|was|s|are|were|been|still|re|started|stop|stopped) +(?:\w+ +){0,2}(?:dating|sleeping with|hooking up with|cheating on|divorced from|married to|engaged to|seeing someone)\b"),
    ("private", r"\b(?:he|she|they) +(?:\w+ +){0,2}(?:dating|sleeping with|hooking up with|cheating on)\b"),
    ("private", r"\b(?:cheated|cheats) on (?:his|her|their)\b|\b(?:his|her|their) (?:ex|ex wife|ex husband|ex girlfriend|ex boyfriend|divorce|affair|girlfriend|boyfriend|wife|husband|love life|sex life)\b"),
    ("private", r"\b(?:homewrecker|gold digger|slept (?:his|her|their) way|(?:is|s) (?:secretly |totally |obviously )?(?:gay|lesbian|bisexual|closeted)(?= *(?:$|[.,!?])))\b"),
]
COMPILED: list = [(topic, re.compile(rx)) for topic, rx in RULES]
_PERSON = re.compile(r"\b(?:he|she|him|her|his|hers|himself|herself|they|them|their|actor|actress|star|celebrity|this guy|that guy|this girl|"
                     r"that girl|this man|that man|this woman|that woman|dude|the casting|this casting|in real life|irl)\b")
# "The book is too old", "that chapter is so short": the thing being judged is not a person.
_THING = re.compile(r"\b(?:book|books|chapter|chapters|story|stories|series|plot|page|pages|cloak|coat|dress|sword|dagger|crown|castle|collage|photo|picture|"
                    r"layout|caption|font|list|wait|chance|chances|budget|film|movie|show|season|episode|scene|trailer|it|its|this|that|which|i|im|my|me|we|you|your)\b *(?:'?s|is|was|are|were|looks?|feels?|seems?|m|re)?\s*$")
_WINGS = re.compile(r"\b(?:wings?|horns?|tail|fangs?|claws?|scales|antlers?|dragon|wolf|raven|cat|beast)\b")


def plain(text):
    """Lower case, no accents, every apostrophe and symbol a space, 3+ repeated letters shortened."""
    s = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9.,!?;:()\n]+", " ", s)
    return re.sub(r"(.)\1{2,}", r"\1\1", s)


def _names(names):
    """The words that name somebody: "Prince Caelan" -> caelan, prince caelan (titles alone don't count)."""
    out = set()
    for n in names or []:
        p = re.sub(r"[^a-z0-9 ]+", " ", plain(n)).strip()
        if p:
            out.add(p)
            out.update(w for w in p.split() if len(w) > 2 and w not in _TITLES)
    return out


_TITLES = {"the", "lord", "lady", "prince", "princess", "queen", "king", "captain", "empress", "emperor", "alpha", "headmistress", "god", "of",
           "deep", "winter", "von", "van", "ser", "sir", "general", "drowned", "commander"}


def _mentions(sentence, names):
    return any(re.search(r"\b" + re.escape(n) + r"(?: s)?\b", sentence) for n in names)


def check(text, stars=(), characters=(), real=True, extra=()):
    whole = plain(text)
    for w in extra or []:
        p = re.sub(r"[.,!?;:()]", " ", plain(w)).strip()
        if p and re.search(r"\b" + re.escape(p) + r"\b", whole):
            return _hit("", p)
    star_words, char_words = _names(stars), _names(characters)
    star_words -= char_words
    last = None  # what the sentence before was about: "Isolde walks in. She is too old for games."
    for sentence in [s.strip() for s in re.split(r"[.!?;\n]+", whole) if s.strip()]:
        about_star, about_char = _mentions(sentence, star_words), _mentions(sentence, char_words)
        if about_char and not about_star:
            last = "character"
        elif about_star:
            last = "star"
        for topic, rx in COMPILED:
            for m in rx.finditer(sentence):
                before = sentence[:m.start()]
                if _THING.search(before) and not about_star:
                    continue
                if topic == "body" and _WINGS.search(sentence):
                    continue  # fae wings, horns and fangs are never a real person's
                if about_star:
                    if about_char and not _star_is_nearer(sentence, m.start(), star_words, char_words):
                        continue
                    return _hit(topic, m.group(0))
                if about_char or last == "character":
                    continue
                person = _PERSON.search(sentence)
                if real and (person or not before.strip()):
                    return _hit(topic, m.group(0))
                if not real and re.search(r"\b(?:actor|actress|celebrity|in real life|irl)\b", sentence):
                    return _hit(topic, m.group(0))
    return None


def _star_is_nearer(sentence, at, stars, chars):
    def last_before(names):
        spots = [m.start() for n in names for m in re.finditer(r"\b" + re.escape(n) + r"\b", sentence[:at])]
        return max(spots) if spots else -1
    s, c = last_before(stars), last_before(chars)
    return s >= c


def _hit(topic, words):
    out = {"topic": topic, "words": words.strip()[:60], "tip": TIP}
    out["message"] = (MESSAGE % TOPICS[topic]) if topic else "One of these words isn't used on PerfectCast. Could you put it another way?"
    return out
