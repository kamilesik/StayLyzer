"""Wspólne pobieranie JSON przez HTTP: ponawianie po błędach 429/5xx, bez dodatkowych bibliotek."""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "SmartPortier/1.0 (+https://github.com/kamilesik/staylyzer)"
MAX_WAIT = 300


def retry_after(value, default):
    """Nagłówek Retry-After w sekundach; GUS dopisuje jednostkę ("21996 sek")."""
    m = re.match(r"\s*(\d+(?:\.\d+)?)", value or "")
    return float(m.group(1)) if m else default


def get(url, params=None, headers=None, retries=4, backoff=5.0, timeout=60, opener=None):
    if params:
        url = f"{url}?{urllib.parse.urlencode(params, doseq=True)}"
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=h)
            with (opener.open if opener else urllib.request.urlopen)(req, timeout=timeout) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504):
                raise
            wait = retry_after(e.headers.get("Retry-After"), backoff * (2 ** i))
            if wait > MAX_WAIT:   # np. GUS po przekroczeniu limitu każe czekać godzinami: nie czekamy
                raise
        except urllib.error.URLError as e:
            last = e
            wait = backoff * (2 ** i)
        if i < retries - 1:
            time.sleep(min(wait, MAX_WAIT))
    raise last


def get_json(url, params=None, **kw):
    return json.loads(get(url, params, **kw))
