from anvil import *

from ._anvil_designer import ShopRowTemplate
from ... import state


class ShopRow(ShopRowTemplate):
    """One shop link in the admin page: name, country, address with {q}, and whether it pays. Edits go into item."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x = self.item
        self.name_box.text, self.url_box.text, self.paid_box.checked = x.get("name") or "", x.get("url") or "", bool(x.get("paid"))
        self.country_box.items = [(c[0], c[1]) for c in x["_countries"]]
        self.country_box.selected_value = x.get("country") or ""
        for box, label in ((self.name_box, "Shop's name"), (self.country_box, "Country"), (self.url_box, "Address")):
            state.set_control_attr(box, "aria-label", label)

    def read(self):
        """What the boxes say right now (Save asks: a tick made just before may not have raised its event yet)."""
        self.item.update(name=self.name_box.text or "", url=self.url_box.text or "", country=self.country_box.selected_value or "", paid=bool(self.paid_box.checked))
        return {k: self.item[k] for k in ("name", "url", "country", "paid")}

    @handle("name_box", "change")
    def name_box_change(self, **event_args):
        self.item["name"] = self.name_box.text or ""

    @handle("url_box", "change")
    def url_box_change(self, **event_args):
        self.item["url"] = self.url_box.text or ""

    @handle("country_box", "change")
    def country_box_change(self, **event_args):
        self.item["country"] = self.country_box.selected_value

    @handle("paid_box", "change")
    def paid_box_change(self, **event_args):
        self.item["paid"] = bool(self.paid_box.checked)

    @handle("remove_button", "click")
    def remove_button_click(self, **event_args):
        self.parent.raise_event("x-remove", row=self.item)
