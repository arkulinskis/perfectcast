import anvil.server
from anvil import *

from ._anvil_designer import LandingTemplate
from ... import pc, router, state

# The app's video on the Addanapp YouTube channel (APP_MAKER/youtube/manifest.json), shown in the Watch section.
YT_VIDEO = "U1_LxOTsrco"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "RmezxqTV8YU"


SCENE = {  # the same keys and words as server_code/Looks.py SCENE
    "coat": ("Coat", [["cloak", "Hooded cloak"], ["fur", "Fur mantle"], ["armour", "Armour"], ["leather", "Leathers"], ["silk", "Court silk"], ["feather", "Feathers"]]),
    "weather": ("Weather", [["stars", "Stars"], ["snow", "Snow"], ["rain", "Rain"], ["embers", "Embers"], ["petals", "Petals"], ["storm", "Storm"]]),
    "light": ("Light", [["candle", "Candlelight"], ["moon", "Moonlight"], ["dawn", "First light"], ["witch", "Witchlight"], ["ruby", "Blood moon"]]),
    "weapon": ("In their hand", [["dagger", "Dagger"], ["sword", "Longsword"], ["bow", "Bow"], ["staff", "Staff"], ["book", "Forbidden book"], ["rose", "Thorned rose"], ["none", "Nothing"]]),
}


class Landing(LandingTemplate):
    """#landing, the front page for visitors (and "About" for members): a scene to play with at once (the cloaked figure on
    the open book), a live shelf row, how it works, what else there is, FAQ, the videos. "Cast this mood" takes the choices
    along into the builder. The words for the choices come with the page (SCENE), so the first tap needs no server."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)
        me = state.me()
        n = self.dom_nodes
        if me:
            n["browse"].textContent = "Open the shelf"
        self.look: dict = {"coat": "cloak", "weather": "snow", "light": "candle", "weapon": "dagger"}
        draft = pc.kept("mood")
        if draft and not draft.get("char"):
            self.look.update({k: v for k, v in (draft.get("look") or {}).items() if k in SCENE})
        self.picks = pc.loose({"coat": self.coat_pick, "weather": self.weather_pick, "light": self.light_pick, "weapon": self.weapon_pick})
        for part, (label, options) in SCENE.items():
            self.picks[part].fill(part, options, label)
            self.picks[part].value = self.look[part]
            self.picks[part].add_event_handler("x-pick", self._picked)
        self.stage.add_event_handler("x-part", self._tapped)
        self.stage.look = self.look
        try:
            d = anvil.server.call_s("get_shelf")
        except Exception:
            d = None
        if d and d.get("books"):
            self.shelf_panel.items = d["books"][:10]
            pc.show(n["shelf"], True)

    def _picked(self, **event_args):
        self.look[event_args["part"]] = event_args["value"]
        self.stage.look = self.look

    def _tapped(self, **event_args):
        if event_args.get("part") in SCENE:
            self.picks[event_args["part"]].step()

    @handle("cast_button", "click")
    def cast_button_click(self, **event_args):
        pc.keep("mood", {"char": "", "look": self.look, "words": ""})
        router.go("mood")

    def _play(self, event):
        """Swap the video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_VIDEO + '?autoplay=1&rel=0&playsinline=1" '
            'title="PerfectCast video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')


    def _play_howto(self, event):
        """Swap the how-to video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame_howto"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_HOWTO + '?autoplay=1&rel=0&playsinline=1" '
            'title="PerfectCast how-to video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')