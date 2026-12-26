"""Shared server helpers: time, permissions, input cleaning, rate limits, app settings.

Every other server module imports this as `from . import common as C`.
Rules every callable follows:
  - check who is calling (C.me() / C.require_user() / C.require_admin()) before touching data
  - return JSON-friendly values only (dicts, lists, str, numbers, bools, None); dates via C.iso()
  - expected problems return C.fail("Message the user can read"); the page shows it
"""
import datetime as dt
import re

import anvil.server
import anvil.users
from anvil.tables import TransactionConflict, app_tables


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(v):
    """date/datetime -> ISO string (datetimes in UTC), anything else unchanged."""
    if isinstance(v, dt.datetime):
        if v.tzinfo is None:
            v = v.replace(tzinfo=dt.timezone.utc)
        return v.astimezone(dt.timezone.utc).isoformat()
    if isinstance(v, dt.date):
        return v.isoformat()
    return v


def fail(message):
    return {"ok": False, "error": message}


def ok(**data):
    data["ok"] = True
    return data


def text(value, limit=200, multiline=False):
    """Clean user text: str, trimmed, length-capped; single-line unless multiline."""
    s = "" if value is None else str(value)
    s = s.replace("\r\n", "\n").strip()
    if not multiline:
        s = re.sub(r"\s+", " ", s)
    else:
        s = re.sub(r"\n{3,}", "\n\n", s)
    return s[:limit]


def me():
    """The signed-in member, or None. A blocked member (enabled = False) is treated as a visitor."""
    u = anvil.users.get_user()
    return None if u is not None and u["enabled"] is False else u


def require_user():
    u = me()
    if u is None:
        raise anvil.server.PermissionDenied("Please sign in first.")
    return u


def is_admin(user):
    return bool(user is not None and user["is_admin"])


def require_admin():
    u = require_user()
    if not is_admin(u):
        raise anvil.server.PermissionDenied("Only admins can do that.")
    return u


def name_of(user):
    """The name other people see: only what the person typed. Never built from the email address."""
    if user is None:
        return "Someone"
    name = (user["display_name"] or "").strip()
    return name if name and "@" not in name else "A fan"


def col(row, name, default=None):
    """A column that may not exist yet (added 2026-11-20; the live app keeps working until the schema is accepted)."""
    try:
        v = row[name]
    except TransactionConflict:
        raise  # somebody saved at the same moment: @in_transaction must see this and try again
    except Exception:
        return default
    return default if v is None else v


def put(row, **values):
    """Write optional columns in their own guarded statement; False if the schema doesn't have them yet."""
    try:
        row.update(**values)
        return True
    except TransactionConflict:
        raise
    except Exception as e:  # missing column (type differs by runtime); print so a real write error is visible
        print("optional write %s failed: %r" % (sorted(values), e))
        return False


def opt_table(name):
    """An app table that may not exist yet (new tables wait for the user's Schema Mismatch click), else None."""
    try:
        return getattr(app_tables, name)
    except AttributeError:
        return None




SETTING_UP = "This part of PerfectCast is still being set up. Please try again later."


def row_by_key(table, key):
    """The row with this random key (keys come from the browser), or None."""
    if table is None or not isinstance(key, str) or not 6 <= len(key) <= 40:
        return None
    return table.get(key=key)


def whole(value, low, high):
    """An int between low and high, or None for anything else (numbers come from the browser)."""
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        n = int(value)
    except (TypeError, ValueError):
        return None
    return n if low <= n <= high else None


def row_by_id(table, row_id):
    """get_by_id that returns None for a missing or malformed id (ids come from the browser)."""
    if not isinstance(row_id, str) or not row_id:
        return None
    try:
        return table.get_by_id(row_id)
    except TransactionConflict:
        raise
    except Exception:
        return None


def rate_limited(key, limit, seconds):
    """True if this browser session already did `key` `limit` times in the last `seconds`."""
    stamp = now()
    store = "rate_" + key
    recent = [t for t in (anvil.server.session.get(store) or [])
              if (stamp - dt.datetime.fromisoformat(t)).total_seconds() < seconds]
    if len(recent) >= limit:
        return True
    getattr(anvil.server, "session")[store] = recent + [stamp.isoformat()]
    return False


def get_setting(key, default=None):
    row = app_tables.app_settings.get(key=key)
    return default if row is None else row["value"]


def set_setting(key, value):
    row = app_tables.app_settings.get(key=key)
    if row is None:
        app_tables.app_settings.add_row(key=key, value=value)
    else:
        row["value"] = value


# ----------------------------------------------------------------------------------------------- this app
import secrets  # noqa: E402
import unicodedata  # noqa: E402

_ALPHABET = "abcdefghijkmnpqrstuvwxyz23456789"  # no look-alikes (l, 1, o, 0)


def token(n=10):
    """A random, URL-safe key (books, characters, castings, photos)."""
    return "".join(secrets.choice(_ALPHABET) for _ in range(n))


def star_key(name):
    """'  Saoirse   Vále ' -> 'saoirse-vale': one key for every spelling of a celebrity's name."""
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:60]


def user_ref(user):
    """What other people may see of a member: never the email."""
    if user is None:
        return {"id": None, "name": "A former fan"}
    return {"id": user.get_id(), "name": name_of(user)}
