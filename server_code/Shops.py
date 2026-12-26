"""The bookshop shelf: links to buy or borrow a book, by country, entered by an admin.

A paid link is always shown with the words "Ad, paid link" beside it. The shelf is off and invisible until an admin has
entered their own partner addresses and switched it on. Addresses are templates: {title}, {author} and {q} (both) are
filled in per book. Nothing is counted and nobody is followed: no click is stored, and the links send no referrer.
"""
import re
from urllib.parse import quote_plus

import anvil.server

from . import common as C

COUNTRIES = [("", "Every country"), ("CA", "Canada"), ("US", "United States"), ("GB", "United Kingdom"), ("IE", "Ireland"), ("AU", "Australia"),
             ("NZ", "New Zealand"), ("FR", "France"), ("DE", "Germany"), ("ES", "Spain"), ("IT", "Italy"), ("LV", "Latvia"), ("NL", "Netherlands")]
LIBRARY = "https://search.worldcat.org/search?q={q}"  # a library catalogue: free, nobody pays for this link


def settings():
    s = C.get_setting("shops") or {}
    return {"on": bool(s.get("on")), "links": s.get("links") if isinstance(s.get("links"), list) else []}


def fill(template, b):
    q = {"title": b["title"] or "", "author": b["author"] or ""}
    return (template.replace("{title}", quote_plus(q["title"])).replace("{author}", quote_plus(q["author"]))
            .replace("{q}", quote_plus((q["title"] + " " + q["author"]).strip())))


def for_book(b, me):
    """The shelf of one book. Example books aren't for sale anywhere, so they have none (admins see a preview)."""
    if b["is_demo"] and not C.is_admin(me):
        return None
    s = settings()
    links = [{"name": x["name"], "country": x.get("country") or "", "paid": bool(x.get("paid")), "url": fill(x["url"], b)} for x in s["links"]] if s["on"] else []
    return {"links": links, "library": fill(LIBRARY, b), "countries": [[k, v] for k, v in COUNTRIES if k in {x["country"] for x in links}], "preview": bool(b["is_demo"])}


@anvil.server.callable(require_user=True)
def admin_shops():
    C.require_admin()
    return C.ok(shops=settings(), countries=[[v, k] for k, v in COUNTRIES])


@anvil.server.callable(require_user=True)
def admin_save_shops(on, links):
    C.require_admin()
    clean = []
    for x in links if isinstance(links, list) else []:
        if not isinstance(x, dict):
            continue
        name, url = C.text(x.get("name"), 40), C.text(x.get("url"), 400)
        if not name and not url:
            continue
        if len(name) < 2:
            return C.fail("Every shop needs a name.")
        if not re.fullmatch(r"https://(?:[a-z0-9-]+\.)+[a-z]{2,24}/[^\s<>\"'\\]*", url, re.I) or not re.search(r"\{(title|q)\}", url):
            return C.fail("%s: the address starts with https:// and holds {q} or {title} where the book goes." % name)
        clean.append({"name": name, "url": url, "country": x.get("country") if x.get("country") in dict(COUNTRIES) else "", "paid": bool(x.get("paid"))})
    if on and not clean:
        return C.fail("Add at least one shop before you switch the shelf on.")
    C.set_setting("shops", {"on": bool(on), "links": clean[:60]})
    return C.ok(shops=settings())
