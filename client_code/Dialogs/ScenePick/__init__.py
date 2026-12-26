from anvil import *

from ._anvil_designer import ScenePickTemplate

PARTS = {"coat": "Coat", "weather": "Weather", "light": "Light", "weapon": "In their hand"}


class ScenePick(ScenePickTemplate):
    """Choose a scene for a ballot. Closes with {look, label} or None."""

    def __init__(self, options=None, **properties):
        super().__init__(**properties)
        self._options: dict = options or {}
        self._look = {"coat": "fur", "weather": "stars", "light": "moon", "weapon": "sword"}
        for part, label in PARTS.items():
            pick = getattr(self, part + "_pick")
            pick.fill(part, self._options[part], label)
            pick.value = self._look[part]
            pick.add_event_handler("x-pick", self._picked)
        self.look.look = self._look

    def _picked(self, **event_args):
        self._look[event_args["part"]] = event_args["value"]
        self.look.look = self._look

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        words = [text for part in PARTS for k, text in self._options[part] if k == self._look[part]]
        label = ", ".join([words[0]] + [w[0].lower() + w[1:] for w in words[1:]])
        self.raise_event("x-close-alert", value={"look": self._look, "label": label})
