#!/usr/bin/env python3
"""Add new Friday Classics episodes from the Mirchi Bangla YouTube channel to data/episodes.json.

How it finds new uploads:
  * If the YT_API_KEY environment variable is set, it uses the official YouTube Data API
    (reliable, gives exact durations, can look back several weeks).
  * Otherwise it reads the channel's public RSS feed (no key needed, but the feed only lists
    the 15 newest uploads, so the workflow runs every day to never miss one).

An upload counts as Friday Classics when its title or description mentions
"Friday Classics" or "World Classics".

Corrections you write in data/corrections.txt always win over what this script works out.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "data" / "episodes.json"
CORRECTIONS = ROOT / "data" / "corrections.txt"
CHANNEL = ROOT / "data" / "channel.json"

HANDLE = "MirchiBangla"
LOCAL_TZ = ZoneInfo("Asia/Kolkata")  # Mirchi Bangla publishes on Kolkata time
MATCH = re.compile(r"friday\s*classics|world\s*classics", re.I)
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

# --------------------------------------------------------------------------------------
# Writers. Each entry: display name -> spellings seen in titles (English or Bengali).
# Add a line here if a new writer keeps showing up under a different spelling.
# --------------------------------------------------------------------------------------
BENGALI_WRITERS = {
    "Satyajit Ray": ["satyajit ray", "সত্যজিৎ রায়", "সত্যজিত রায়"],
    "Rabindranath Tagore": ["rabindranath tagore", "rabindranath", "রবীন্দ্রনাথ ঠাকুর", "রবীন্দ্রনাথ"],
    "Bibhutibhushan Bandyopadhyay": ["bibhutibhushan bandyopadhyay", "bibhutibhusan bandyopadhyay",
                                     "bhibhutibhusan bandhopadhyay", "bibhutibhushan", "বিভূতিভূষণ বন্দ্যোপাধ্যায়", "বিভূতিভূষণ"],
    "Saradindu Bandyopadhyay": ["saradindu bandyopadhyay", "sharadindu bandyopadhyay", "saradindu", "শরদিন্দু বন্দ্যোপাধ্যায়", "শরদিন্দু"],
    "Sarat Chandra Chattopadhyay": ["sarat chandra chattopadhyay", "saratchandra chattopadhyay",
                                    "sarat chandra chattopadhay", "শরৎচন্দ্র চট্টোপাধ্যায়", "শরৎচন্দ্র"],
    "Bankim Chandra Chattopadhyay": ["bankimchandra chattopadhyay", "bankim chandra chattopadhyay", "বঙ্কিমচন্দ্র চট্টোপাধ্যায়", "বঙ্কিমচন্দ্র"],
    "Subodh Ghosh": ["subodh ghosh", "সুবোধ ঘোষ"],
    "Premendra Mitra": ["premendra mitra", "প্রেমেন্দ্র মিত্র"],
    "Narendranath Mitra": ["narendranath mitra", "narendra nath mitra", "নরেন্দ্রনাথ মিত্র"],
    "Parashuram (Rajshekhar Basu)": ["parashuram (rajeshekhar basu)", "parashuram (rajshekhar basu)", "parashuram",
                                     "rajshekhar basu", "পরশুরাম"],
    "Prabhat Kumar Mukhopadhyay": ["prabhat kumar mukhopadhyay", "prabhat kumar mukherjee", "প্রভাতকুমার মুখোপাধ্যায়"],
    "Tarapada Ray": ["tarapada ray", "tarapada roy", "তারাপদ রায়"],
    "Pracheta Gupta": ["pracheta gupta", "প্রচেত গুপ্ত"],
    "Ullas Mallick": ["ullas mallick", "উল্লাস মল্লিক"],
    "Narayan Gangopadhyay": ["narayan gangopadhyay", "narayan gangyopadhyay", "নারায়ণ গঙ্গোপাধ্যায়"],
    "Sukumar Ray": ["sukumar ray", "সুকুমার রায়"],
    "Trailokyanath Mukhopadhyay": ["trailokyanath mukhopadhyay", "troilokyanath mukhopadhyay", "ত্রৈলোক্যনাথ মুখোপাধ্যায়"],
    "Shirshendu Mukhopadhyay": ["shirshendu mukhopadhyay", "শীর্ষেন্দু মুখোপাধ্যায়"],
    "Kalkut (Samaresh Basu)": ["kalkut", "kalkoot", "samaresh basu", "কালকূট", "সমরেশ বসু"],
    "Upendrakishore Ray Chowdhury": ["upendrakishore ray chowdhury", "upendrakishore raychowdhury", "উপেন্দ্রকিশোর রায়চৌধুরী"],
    "Sunil Gangopadhyay": ["sunil gangopadhyay", "সুনীল গঙ্গোপাধ্যায়"],
    "Tarashankar Bandyopadhyay": ["tarashankar bandyopadhyay", "তারাশঙ্কর বন্দ্যোপাধ্যায়"],
    "Manik Bandyopadhyay": ["manik bandyopadhyay", "manik bandopadhyay", "মানিক বন্দ্যোপাধ্যায়"],
    "Banaphool": ["banaphool", "bonophul", "বনফুল"],
    "Ashapurna Devi": ["ashapurna devi", "আশাপূর্ণা দেবী"],
    "Leela Majumdar": ["leela majumdar", "লীলা মজুমদার"],
    "Syed Mujtaba Ali": ["syed mujtaba ali", "সৈয়দ মুজতবা আলী"],
    "Shibram Chakraborty": ["shibram chakraborty", "শিবরাম চক্রবর্তী"],
    "Hemendra Kumar Ray": ["hemendra kumar ray", "হেমেন্দ্রকুমার রায়"],
    "Kazi Nazrul Islam": ["kazi nazrul islam", "কাজী নজরুল ইসলাম"],
    "Humayun Ahmed": ["humayun ahmed", "হুমায়ূন আহমেদ"],
    "Bimal Mitra": ["bimal mitra", "বিমল মিত্র"],
    "Samaresh Majumdar": ["samaresh majumdar", "সমরেশ মজুমদার"],
    "Mahasweta Devi": ["mahasweta devi", "মহাশ্বেতা দেবী"],
    "Suchitra Bhattacharya": ["suchitra bhattacharya", "সুচিত্রা ভট্টাচার্য"],
}
WORLD_WRITERS = {
    "William Shakespeare": ["william shakespeare", "shakespeare"],
    "Charles Dickens": ["charles dickens"],
    "Jane Austen": ["jane austen"],
    "Mark Twain": ["mark twain"],
    "O. Henry": ["o. henry", "o henry", "o' henry"],
    "Victor Hugo": ["victor hugo"],
    "Fyodor Dostoevsky": ["fyodor dostoevsky", "dostoevsky"],
    "Leo Tolstoy": ["leo tolstoy", "tolstoy"],
    "H. G. Wells": ["h.g. wells", "h. g. wells", "hg wells"],
    "Jules Verne": ["jules verne"],
    "W. Somerset Maugham": ["w. somerset maugham", "somerset maugham"],
    "Washington Irving": ["washington irving"],
    "Robert Louis Stevenson": ["robert louis stevenson"],
    "Charlotte Bronte": ["charlotte brontë", "charlotte bronte"],
    "Emily Bronte": ["emily brontë", "emily bronte"],
    "George Orwell": ["george orwell"],
    "Albert Camus": ["albert camus"],
    "Nikolai Gogol": ["nikolai gogol"],
    "Ernest Hemingway": ["ernest hemingway"],
    "Rudyard Kipling": ["rudyard kipling"],
    "Oscar Wilde": ["oscar wilde"],
    "Franz Kafka": ["franz kafka"],
    "Nathaniel Hawthorne": ["nathaniel hawthorne"],
    "George Eliot": ["george eliot"],
    "Herman Melville": ["herman melville"],
    "Thomas Hardy": ["thomas hardy"],
    "Maxim Gorky": ["maxim gorky"],
    "Mary Shelley": ["mary shelley"],
    "Jonathan Swift": ["jonathan swift"],
    "Daniel Defoe": ["daniel defoe"],
    "Lewis Carroll": ["lewis carroll"],
    "Louisa May Alcott": ["louisa may alcott"],
    "George Bernard Shaw": ["george bernard shaw", "bernard shaw"],
    "Henrik Ibsen": ["henrik ibsen"],
    "Guy de Maupassant": ["guy de maupassant", "maupassant"],
    "Charlotte Perkins Gilman": ["charlotte perkins gilman"],
    "Shirley Jackson": ["shirley jackson"],
    "Gabrielle-Suzanne Barbot de Villeneuve": ["gabrielle-suzanne barbot de villeneuve"],
    "L. Frank Baum": ["l. frank baum", "frank baum"],
    "D. H. Lawrence": ["d. h. lawrence", "d.h. lawrence"],
    "James Fenimore Cooper": ["james fenimore cooper"],
    "Arthur Conan Doyle": ["arthur conan doyle", "conan doyle"],
    "Edgar Allan Poe": ["edgar allan poe"],
    "Anton Chekhov": ["anton chekhov", "chekhov"],
    "Alexandre Dumas": ["alexandre dumas"],
    "Jack London": ["jack london"],
    "Bram Stoker": ["bram stoker"],
    "Ivan Turgenev": ["ivan turgenev"],
    "Gustave Flaubert": ["gustave flaubert"],
    "Virginia Woolf": ["virginia woolf"],
    "F. Scott Fitzgerald": ["f. scott fitzgerald", "scott fitzgerald"],
    "John Steinbeck": ["john steinbeck"],
    "Miguel de Cervantes": ["miguel de cervantes", "cervantes"],
    "Antoine de Saint-Exupery": ["antoine de saint-exupéry", "antoine de saint-exupery", "saint-exupéry"],
    "Hans Christian Andersen": ["hans christian andersen"],
    "Kahlil Gibran": ["kahlil gibran"],
    "Alexander Pushkin": ["alexander pushkin", "pushkin"],
    "Harper Lee": ["harper lee"],
    "Emily Dickinson": ["emily dickinson"],
}

# Words in titles that are series labels, not story or writer names.
BOILERPLATE = [
    r"mirchi\s*bangla", r"mirchi", r"friday\s*world\s*classics", r"friday\s*classics", r"world\s*classics",
    r"bengali\s*audio\s*(story|stories|drama)", r"bangla\s*audio\s*(story|stories|drama)",
    r"audio\s*(story|stories|drama)", r"bengali\s*(translation|horror story|comedy story)",
    r"bangla\s*translation", r"বাংলা\s*অনুবাদ", r"comedy\s*horror\s*story", r"comedy\s*story", r"love\s*story",
    r"romantic\s*stories", r"classic\s*comedy", r"action,?\s*adventure", r"ভূতের\s*গল্প", r"ghost\s*story",
    r"[’']s\s*(?:classic\s*)?tragedy", r"classic\s*tragedy",
]
BOILER_RE = re.compile(r"\b(?:" + "|".join(BOILERPLATE) + r")\b", re.I)
GENERIC_WORDS = {"stories", "story", "classics", "classic", "special", "collection", "tragedy", "comedy", "audio", "drama"}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[“”\"]", "", s)
    return re.sub(r"\s+", " ", s).strip(" .,-–—:;")


ALIASES = []  # (normalised alias, display name, is_world)
for table, world in ((BENGALI_WRITERS, False), (WORLD_WRITERS, True)):
    for name, spellings in table.items():
        for sp in spellings + [name]:
            ALIASES.append((norm(sp), name, world))
ALIASES.sort(key=lambda a: -len(a[0]))  # longest first, so "parashuram (rajeshekhar basu)" beats "parashuram"
WORLD_NAMES = set(WORLD_WRITERS)


def is_bengali(s: str) -> bool:
    letters = [c for c in s if c.isalpha()]
    return bool(letters) and all("ঀ" <= c <= "৿" for c in letters)


def writer_of_token(tok: str):
    """Return (writer, exact) if the token names a known writer. exact=False means the name is
    only part of the token (e.g. "Tarapada Roy-er Duti Golpo")."""
    t = norm(tok)
    for alias, name, _ in ALIASES:
        if t == alias:
            return name, True
    for alias, name, _ in ALIASES:
        if alias in t:
            rest = t.replace(alias, " ")
            rest_words = [w for w in re.split(r"[\s()]+", rest) if w]
            exact = all(w in GENERIC_WORDS for w in rest_words)
            # avoid matching very short aliases inside unrelated words
            if len(alias) < 6 and not re.search(r"(^|\s)" + re.escape(alias) + r"(\s|$)", t):
                continue
            return name, exact
    return None, False


def clean_token(tok: str) -> str:
    tok = html.unescape(tok)
    tok = BOILER_RE.sub(" ", tok)
    tok = re.sub(r"\s+", " ", tok).strip(" -–—:;,.")
    return tok


def strip_bengali_parens(s: str) -> str:
    """'Mother (মাদার)' -> 'Mother'."""
    return re.sub(r"\s*\(([^)]*)\)", lambda m: "" if is_bengali(m.group(1)) else m.group(0), s).strip()


def parse_title(title: str) -> dict:
    """Work out story, writer and category from a video title."""
    raw = html.unescape(title)
    low = raw.lower()
    tokens = [clean_token(t) for t in raw.split("|")]
    tokens = [t for t in tokens if t and not re.fullmatch(r"best of", t, re.I)]

    if re.search(r"\bbest of\b", low):
        category = "Compilation"
    elif re.search(r"\bspecial\b", low):
        category = "Special"
    else:
        category = None  # decided after the writer is known

    # Writer: a token that *is* a writer name, else one that contains a writer name.
    writer, writer_idx = None, None
    for i, t in enumerate(tokens):
        w, exact = writer_of_token(t)
        if w and exact:
            writer, writer_idx = w, i
            break
    if not writer:
        for i, t in enumerate(tokens):
            w, _ = writer_of_token(t)
            if w:
                writer = w
                break

    # Story: first English token that isn't the writer; Bengali only if nothing else.
    story = None
    for i, t in enumerate(tokens):
        if i == writer_idx or is_bengali(t):
            continue
        if writer_of_token(t)[1]:
            continue
        story = t
        break
    if story is None:
        rest = [t for i, t in enumerate(tokens) if i != writer_idx]
        story = rest[0] if rest else (tokens[0] if tokens else raw.strip())
    story = strip_bengali_parens(story)

    guessed = False
    if category in ("Compilation", "Special"):
        if category == "Compilation":
            pieces = [t for t in tokens if not is_bengali(t) and not writer_of_token(t)[1]]
            story = "Best of Friday Classics" + (f" ({', '.join(pieces)})" if pieces else "")
        writer = writer or "Various"
    elif not writer:
        # Fall back to a name-shaped English token after the story (2-3 capitalised words).
        after = False
        for t in tokens:
            if t == story or strip_bengali_parens(t) == story:
                after = True
                continue
            if after and not is_bengali(t) and re.fullmatch(r"[A-Z][\w.'’-]*(\s[A-Z][\w.'’-]*){1,2}", t.strip()):
                writer, guessed = t.strip(), True
                break
    if category is None:
        category = "World Classic" if (re.search(r"world\s*classics", low) or writer in WORLD_NAMES) else "Bengali Classic"

    out = {"story": story, "writer": writer or "Unknown", "category": category}
    if guessed or not writer:
        out["needsReview"] = True
    return out


# --------------------------------------------------------------------------------------
# Fetching
# --------------------------------------------------------------------------------------
def looks_like_episode(title: str, link: str = "", seconds=None) -> bool:
    """Skip promo clips and Shorts. Every real episode title is split with '|' and runs for minutes,
    while promos look like "শুনুন World Classics-এ Julius Caesar"."""
    if "/shorts/" in link:
        return False
    if "|" not in title:
        return False
    if seconds is not None and seconds < 300:
        return False
    return True


def get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def to_local_date(iso: str) -> str:
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return t.astimezone(LOCAL_TZ).date().isoformat()


def iso_duration_seconds(d: str):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return None
    days, h, mi, s = (int(x or 0) for x in m.groups())
    return days * 86400 + h * 3600 + mi * 60 + s


def fetch_with_api(key: str, known: set, newest_known: str) -> list:
    def api(path, **params):
        params["key"] = key
        return json.loads(get(f"https://www.googleapis.com/youtube/v3/{path}?{urllib.parse.urlencode(params)}"))

    ch = api("channels", part="contentDetails", forHandle=HANDLE)
    if not ch.get("items"):
        raise RuntimeError("YouTube API did not find the @MirchiBangla channel")
    item = ch["items"][0]
    save_channel_id(item["id"])
    uploads = item["contentDetails"]["relatedPlaylists"]["uploads"]

    # Look back to two weeks before the newest episode we already have.
    stop_before = (dt.date.fromisoformat(newest_known) - dt.timedelta(days=14)).isoformat() if newest_known else "0000"
    found, token = [], None
    for _ in range(20):  # at most 1,000 uploads
        params = dict(part="snippet", playlistId=uploads, maxResults=50)
        if token:
            params["pageToken"] = token
        page = api("playlistItems", **params)
        oldest_on_page = "9999"
        for it in page.get("items", []):
            sn = it["snippet"]
            vid = sn.get("resourceId", {}).get("videoId")
            pub = sn.get("publishedAt", "")
            if not vid or not pub:
                continue
            oldest_on_page = min(oldest_on_page, pub[:10])
            text = sn.get("title", "") + "\n" + sn.get("description", "")
            if MATCH.search(text):
                found.append({"id": vid, "title": sn.get("title", ""), "published": pub})
        token = page.get("nextPageToken")
        if not token or oldest_on_page < stop_before:
            break

    # Durations and the exact publish time.
    ids = [f["id"] for f in found]
    details = {}
    for i in range(0, len(ids), 50):
        res = api("videos", part="contentDetails,snippet", id=",".join(ids[i:i + 50]))
        for v in res.get("items", []):
            details[v["id"]] = v
    for f in found:
        v = details.get(f["id"])
        if v:
            f["seconds"] = iso_duration_seconds(v["contentDetails"].get("duration", ""))
            f["published"] = v["snippet"].get("publishedAt", f["published"])
            f["title"] = v["snippet"].get("title", f["title"])
    return [f for f in found if looks_like_episode(f["title"], seconds=f.get("seconds"))]


def channel_id() -> str:
    if os.environ.get("YT_CHANNEL_ID"):
        return os.environ["YT_CHANNEL_ID"]
    if CHANNEL.exists():
        cid = json.loads(CHANNEL.read_text()).get("channelId")
        if cid:
            return cid
    page = get(f"https://www.youtube.com/@{HANDLE}").decode("utf-8", "replace")
    m = (re.search(r'"externalId":"(UC[\w-]{22})"', page) or re.search(r'"channelId":"(UC[\w-]{22})"', page)
         or re.search(r"youtube\.com/channel/(UC[\w-]{22})", page))
    if not m:
        raise RuntimeError("Could not find the channel id on the @MirchiBangla page")
    save_channel_id(m.group(1))
    return m.group(1)


def save_channel_id(cid: str):
    CHANNEL.write_text(json.dumps({"handle": "@" + HANDLE, "channelId": cid}, indent=1) + "\n")


def parse_feed(xml_bytes: bytes) -> list:
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
          "media": "http://search.yahoo.com/mrss/"}
    root = ET.fromstring(xml_bytes)
    out = []
    for e in root.findall("a:entry", ns):
        vid = e.findtext("yt:videoId", default="", namespaces=ns)
        title = e.findtext("a:title", default="", namespaces=ns)
        pub = e.findtext("a:published", default="", namespaces=ns)
        desc = e.findtext("media:group/media:description", default="", namespaces=ns)
        link_el = e.find("a:link", ns)
        link = link_el.get("href", "") if link_el is not None else ""
        if vid and pub and MATCH.search(title + "\n" + desc) and looks_like_episode(title, link):
            out.append({"id": vid, "title": title, "published": pub})
    return out


def watch_page_seconds(vid: str):
    try:
        req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}", headers={
            "User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9", "Cookie": "SOCS=CAI; CONSENT=YES+1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = r.read().decode("utf-8", "replace")
        m = re.search(r'"lengthSeconds":"(\d+)"', page)
        if m:
            return int(m.group(1))
        why = "YouTube asked to confirm we are not a bot" if "not a bot" in page else "no length on the page"
        print(f"  (no duration for {vid}: {why}; add a YT_API_KEY secret to get durations)", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"  (no duration for {vid}: {exc})", file=sys.stderr)
    return None


def fetch_with_rss() -> list:
    cid = channel_id()
    found = parse_feed(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
    for f in found:
        f["seconds"] = watch_page_seconds(f["id"])
    return found


# --------------------------------------------------------------------------------------
# Merge
# --------------------------------------------------------------------------------------
def load_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def merge(episodes: list, found: list) -> list:
    """Add newly found uploads and fill in missing durations. Returns the added episodes."""
    by_id = {e["id"]: e for e in episodes}
    added = []
    for f in found:
        if f["id"] in by_id:
            e = by_id[f["id"]]
            if not e.get("seconds") and f.get("seconds"):
                e["seconds"] = f["seconds"]
            continue
        e = {"id": f["id"], "date": to_local_date(f["published"]), **parse_title(f["title"]), "title": f["title"]}
        if f.get("seconds"):
            e["seconds"] = f["seconds"]
        episodes.append(e)
        by_id[e["id"]] = e
        added.append(e)
    episodes.sort(key=lambda e: (e["date"], e["id"]))
    return added


CATEGORY_NAMES = {"bengali classic": "Bengali Classic", "bengali": "Bengali Classic", "world classic": "World Classic",
                  "world": "World Classic", "compilation": "Compilation", "special": "Special"}
CHANGEABLE = {"story", "writer", "category", "date"}


def apply_corrections(episodes: list, text: str) -> list:
    """Apply data/corrections.txt. Each line:  Story name (or video id) | what to change | new value
    or  Story name | remove.  Returns a list of problems, one per line that could not be used."""
    problems = []
    for e in episodes:
        e.pop("hidden", None)  # deleting a "remove" line brings the episode back
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        key = parts[0]
        matches = [e for e in episodes if e["id"] == key] or [
            e for e in episodes if norm(key) in (norm(e["story"]), norm(e.get("storyAsFound", "")))]
        if not matches:
            problems.append(f"Line {n}: no episode is called \u201c{key}\u201d. Copy the story name exactly as the website shows it.")
            continue
        if len(matches) > 1:
            problems.append(f"Line {n}: more than one episode is called \u201c{key}\u201d. Use the video id from its "
                            f"YouTube link instead (the letters after watch?v=).")
            continue
        e = matches[0]
        if len(parts) == 2 and parts[1].lower() == "remove":
            e["hidden"] = True
            continue
        if len(parts) != 3 or not parts[2]:
            problems.append(f"Line {n}: write it as   Story name | writer | New writer name")
            continue
        field, value = parts[1].lower(), parts[2]
        if field not in CHANGEABLE:
            problems.append(f"Line {n}: \u201c{parts[1]}\u201d can't be changed. Use story, writer, category or date.")
            continue
        if field == "category":
            value = CATEGORY_NAMES.get(value.lower())
            if not value:
                problems.append(f"Line {n}: the category must be Bengali, World, Compilation or Special.")
                continue
        if field == "date" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            problems.append(f"Line {n}: write the date as year-month-day, for example 2026-12-11.")
            continue
        if field == "story":
            e.setdefault("storyAsFound", e["story"])
        if field == "writer":
            e.pop("writerNote", None)
        e[field] = value
        e.pop("needsReview", None)
    episodes.sort(key=lambda e: (e["date"], e["id"]))
    return problems


def main() -> int:
    episodes = load_json(EPISODES, [])
    known = {e["id"] for e in episodes}
    newest = max((e["date"] for e in episodes), default="")

    key = os.environ.get("YT_API_KEY", "").strip()
    try:
        found = fetch_with_api(key, known, newest) if key else fetch_with_rss()
        source = "YouTube API" if key else "RSS feed"
    except Exception as exc:  # noqa: BLE001
        if key:
            print(f"YouTube API failed ({exc}); trying the RSS feed instead.", file=sys.stderr)
            found, source = fetch_with_rss(), "RSS feed (API failed)"
        else:
            raise

    before = json.dumps(episodes, sort_keys=True, ensure_ascii=False)
    added = merge(episodes, found)
    problems = apply_corrections(episodes, CORRECTIONS.read_text(encoding="utf-8") if CORRECTIONS.exists() else "")
    after = json.dumps(episodes, sort_keys=True, ensure_ascii=False)
    if after != before:
        EPISODES.write_text(json.dumps(episodes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    lines = [f"Checked the channel using the {source}: {len(found)} Friday Classics uploads in view, {len(added)} new."]
    for e in added:
        flag = "  (please check the writer)" if e.get("needsReview") else ""
        lines.append(f"  + {e['date']}  {e['story']} — {e['writer']} [{e['category']}]{flag}")
    if problems:
        lines.append("Some lines in data/corrections.txt were not used:")
        lines += [f"  ! {p}" for p in problems]
    print("\n".join(lines))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines).replace("  + ", "- ").replace("  ! ", "- ") + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
