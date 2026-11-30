#!/usr/bin/env python3
"""US-China Bill Watch.

Every Monday: pull the bills introduced in Congress over the past week
(Tuesday through Monday), read each bill's text, flag the ones relevant to
U.S.-China relations, and open a review page where you approve or deny them.
Approved bills are appended to an Excel spreadsheet.

Usage:
    python bill_watch.py run                 # this week's window, then open review page
    python bill_watch.py run --end 2026-11-16  # window ending on a given Monday
    python bill_watch.py run --start 2026-11-01 --end 2026-11-16
    python bill_watch.py review              # reopen the review page for undecided bills
"""

import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "config.json"
DATA_DIR = HERE / "data"
SEEN_PATH = DATA_DIR / "seen.json"
PENDING_PATH = DATA_DIR / "pending.json"
LOG_PATH = DATA_DIR / "run.log"
EXPORT_DIR = DATA_DIR / "export"
EXPORT_SEEN_PATH = DATA_DIR / "export_seen.json"
REVIEW_HTML = HERE / "review.html"

API = "https://api.congress.gov/v3"

BILL_LABELS = {
    "HR": ("H.R.", "house-bill"),
    "S": ("S.", "senate-bill"),
    "HRES": ("H.Res.", "house-resolution"),
    "SRES": ("S.Res.", "senate-resolution"),
    "HJRES": ("H.J.Res.", "house-joint-resolution"),
    "SJRES": ("S.J.Res.", "senate-joint-resolution"),
    "HCONRES": ("H.Con.Res.", "house-concurrent-resolution"),
    "SCONRES": ("S.Con.Res.", "senate-concurrent-resolution"),
}

# Bills whose text wasn't published yet and looked irrelevant from the title
# alone get re-checked on later runs for this many days.
NO_TEXT_RETRY_DAYS = 21

# Upper bound on bill text sent to Claude. Very large bills (NDAA, omnibus
# appropriations) exceed this; they are flagged as truncated in the review.
MAX_TEXT_CHARS = 200_000

SHEET_COLUMNS = [
    ("Bill", 12),
    ("Title", 50),
    ("Introduced By", 34),
    ("Party", 7),
    ("State", 7),
    ("Date Introduced", 15),
    ("Summary", 70),
    ("Link", 45),
    ("Date Added", 12),
]


# ---------------------------------------------------------------- utilities

def log(msg):
    line = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    DATA_DIR.mkdir(exist_ok=True)
    with LOG_PATH.open("a") as f:
        f.write(line + "\n")


def load_json(path, default):
    if path.exists():
        return json.loads(path.read_text())
    return default


def save_json(path, obj):
    DATA_DIR.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2))
    tmp.replace(path)


def load_config():
    """Settings from config.json if present. The CONGRESS_API_KEY environment
    variable fills in (or overrides) the key, so cloud runs need no config file."""
    defaults = json.loads((HERE / "config.example.json").read_text()) if (HERE / "config.example.json").exists() else {}
    cfg = {**defaults, **(json.loads(CONFIG_PATH.read_text()) if CONFIG_PATH.exists() else {})}
    if cfg.get("congress_api_key") == "YOUR_CONGRESS_GOV_KEY":
        cfg["congress_api_key"] = ""
    if os.environ.get("CONGRESS_API_KEY"):
        cfg["congress_api_key"] = os.environ["CONGRESS_API_KEY"]
    if not cfg.get("congress_api_key"):
        sys.exit("No Congress.gov API key. Set the CONGRESS_API_KEY environment variable, "
                 "or copy config.example.json to config.json and add it there.")
    return cfg


def congress_for(date):
    return (date.year - 1789) // 2 + 1


def default_window(today=None):
    """Tuesday through Monday. On a Monday, that's the 7 days ending today;
    on any other day, the most recently completed Tue-Mon week."""
    today = today or dt.date.today()
    end = today - dt.timedelta(days=today.weekday())  # Monday of this week
    return end - dt.timedelta(days=6), end


def bill_key(b):
    return f"{b['congress']}-{b['type'].upper()}-{b['number']}"


def bill_label(btype, number):
    return f"{BILL_LABELS.get(btype.upper(), (btype.upper(),))[0]} {number}"


def bill_link(congress, btype, number):
    slug = BILL_LABELS.get(btype.upper(), (None, "bill"))[1]
    return f"https://www.congress.gov/bill/{congress}th-congress/{slug}/{number}"


# --------------------------------------------------------- Congress.gov API

class Congress:
    def __init__(self, key):
        self.key = key
        self.s = requests.Session()

    def get(self, url, **params):
        params.update(api_key=self.key, format="json")
        for attempt in range(5):
            try:
                r = self.s.get(url, params=params, timeout=90)
            except (requests.Timeout, requests.ConnectionError):
                # Congress.gov is sometimes slow, especially from cloud servers.
                if attempt == 4:
                    raise
                time.sleep(10 * (attempt + 1))
                continue
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        r.raise_for_status()

    def bills_introduced_between(self, start, end):
        """Bills with introducedDate in [start, end]. The list endpoint only
        filters by update time, but every new bill is updated on or after the
        day it's introduced, so scanning updates since `start` finds them all."""
        found, offset = {}, 0
        congresses = {congress_for(start), congress_for(end)}
        for congress in congresses:
            offset = 0
            while True:
                d = self.get(f"{API}/bill/{congress}", limit=250, offset=offset,
                             fromDateTime=f"{start}T00:00:00Z", sort="updateDate+desc")
                for b in d.get("bills", []):
                    intro = b.get("introducedDate", "")
                    if start.isoformat() <= intro <= end.isoformat():
                        found[bill_key(b)] = b
                offset += 250
                if "next" not in d.get("pagination", {}):
                    break
        return list(found.values())

    def detail(self, b):
        return self.get(f"{API}/bill/{b['congress']}/{b['type'].lower()}/{b['number']}")["bill"]

    def sub(self, b, name):
        try:
            return self.get(f"{API}/bill/{b['congress']}/{b['type'].lower()}/{b['number']}/{name}")
        except requests.HTTPError:
            return {}

    def tags(self, b):
        """Congress.gov's policy area and legislative subject tags. The policy
        area is usually set soon after introduction; subjects are added by CRS
        weeks or months later."""
        d = self.get(f"{API}/bill/{b['congress']}/{b['type'].lower()}/{b['number']}/subjects", limit=250)
        s = d.get("subjects") or {}
        subjects = sorted(x["name"] for x in s.get("legislativeSubjects") or [] if x.get("name"))
        return (s.get("policyArea") or {}).get("name"), subjects

    def text(self, b):
        """Plain text of the most recent published version, or None."""
        versions = self.sub(b, "text").get("textVersions") or []
        versions = [v for v in versions if v.get("formats")]
        if not versions:
            return None
        versions.sort(key=lambda v: v.get("date") or "")
        fmts = {f["type"]: f["url"] for f in versions[-1]["formats"]}
        url = fmts.get("Formatted Text") or fmts.get("Formatted XML")
        if not url:
            return None
        for attempt in range(3):
            try:
                r = self.s.get(url, timeout=90)
                break
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(10 * (attempt + 1))
        if r.status_code != 200:
            return None
        txt = re.sub(r"<[^>]+>", " ", r.text)
        txt = html.unescape(txt)
        return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", txt)).strip()


NO_TEXT_SUMMARY = "Bill text not yet available."


def purpose_line(text):
    """The bill's official purpose, e.g. "To encourage, enhance, and integrate
    Green Alert plans throughout the United States, and for other purposes."
    It is the paragraph right after "A BILL" (or "RESOLUTION", etc.)."""
    if not text:
        return None
    m = re.search(r"^\s*(?:A BILL|(?:JOINT |CONCURRENT )?RESOLUTION)\s*\n\s*\n(.+?)(?:\n\s*\n|\n\s*_{5,})",
                  text, re.S | re.M)
    if not m:
        return None
    return re.sub(r"\s+", " ", m.group(1)).strip()


def sponsor_info(detail):
    sp = (detail.get("sponsors") or [{}])[0]
    if not sp:
        return {"name": "Unknown", "party": "", "state": ""}
    full = sp.get("fullName", "")
    prefix = full.split(" ")[0] if full.split(" ")[0] in ("Rep.", "Sen.", "Del.", "Resident") else ""
    if prefix == "Resident":
        prefix = "Res. Comm."
    parts = [sp.get("firstName"), sp.get("middleName"), sp.get("lastName")]
    name = " ".join(p for p in parts if p) or full
    return {
        "name": f"{prefix} {name}".strip(),
        "party": sp.get("party", ""),
        "state": sp.get("state", ""),
    }


# ------------------------------------------------------- relevance analysis

SYSTEM_PROMPT = """You screen newly introduced U.S. congressional bills for a policy expert who tracks U.S.-China relations. Your job is to decide whether each bill belongs on that expert's weekly watch list.

Cast a WIDE net. Most relevant bills never mention China by name. A bill is relevant if a U.S.-China relations expert would plausibly want to know it exists, including bills that touch areas where U.S.-China competition, dependence, or friction is a major driver, such as:
- Trade, tariffs, Section 301, de minimis imports, customs enforcement, forced-labor import bans (UFLPA), anti-dumping, trade agreements
- Export controls, sanctions, entity lists, outbound investment, CFIUS and foreign investment screening, foreign ownership of farmland or real estate
- Technology competition: AI, semiconductors and chips, quantum, 5G and telecom equipment, cloud, biotech, genomic data, drones, connected vehicles, LiDAR, batteries, EVs, solar, critical software
- Critical minerals, rare earths, lithium, supply chains, stockpiles, domestic manufacturing and reshoring, pharmaceuticals and active pharmaceutical ingredients, medical supply chains
- U.S. economic and technological competitiveness: advanced manufacturing, industrial policy, the industrial base, STEM and skilled-workforce programs for strategic industries, research funding, patents
- Fentanyl, synthetic opioids, precursor chemicals, money laundering, transnational criminal organizations
- Taiwan, Hong Kong, Tibet, Xinjiang and Uyghurs, Inner Mongolia, human rights, religious freedom, transnational repression, CCP influence operations
- Indo-Pacific security, South China Sea, defense posture, alliances (Japan, Korea, Philippines, Australia, India, AUKUS, Quad), Pacific Islands, military readiness, shipbuilding, defense industrial base, munitions, the NDAA
- Cybersecurity, hacking, espionage, data security and privacy involving foreign adversaries, social media apps (e.g. TikTok), foreign agents and FARA
- Research security, universities, Confucius Institutes, students and visas, scientific collaboration, intellectual property theft
- Energy, ports, cranes, maritime and logistics, infrastructure, space, the Arctic, nuclear, satellites
- Foreign assistance and development finance competing with the Belt and Road, international organizations, global health and pandemic origins, biosecurity
- Countries closely tied to China in U.S. policy: Russia, Iran, North Korea, Cuba, Venezuela, Pakistan (as they relate to China or to "foreign adversaries"/"countries of concern")
- Any bill that uses terms like "foreign adversary", "country of concern", "foreign entity of concern", or "covered nation"

When in doubt, mark it relevant with relevance "low". Only mark a bill not relevant when it clearly has no meaningful connection (e.g. post office namings, purely domestic health or social programs, commemorative resolutions unrelated to Asia, local land conveyances).

For every bill, also write a single plain-English sentence summarizing what the bill does, suitable for a spreadsheet."""


def analyze_with_claude(client, model, bill, text):
    from pydantic import BaseModel
    from typing import List, Literal

    class Verdict(BaseModel):
        relevant: bool
        relevance: Literal["high", "medium", "low", "none"]
        topics: List[str]
        why: str

    truncated = False
    if text and len(text) > MAX_TEXT_CHARS:
        text, truncated = text[:MAX_TEXT_CHARS], True
    body = text or "(Full text has not been published yet. Judge from the title and metadata.)"
    prompt = (
        f"Bill: {bill['label']}\n"
        f"Title: {bill['title']}\n"
        f"Sponsor: {bill['sponsor']} ({bill['party']}-{bill['state']})\n"
        f"Policy area: {bill.get('policy_area') or 'n/a'}\n"
        f"Committees: {', '.join(bill.get('committees') or []) or 'n/a'}\n"
        f"CRS summary: {bill.get('crs_summary') or 'n/a'}\n"
        + ("Note: the bill text below was cut off because the bill is very long.\n" if truncated else "")
        + f"\n<bill_text>\n{body}\n</bill_text>\n\n"
        "Decide whether this bill belongs on the U.S.-China watch list. "
        "`why` is one short sentence on the China connection (or why there is none). "
        "`topics` is 1-4 short tags."
    )
    resp = client.beta.messages.parse(
        model=model,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": "low"},
        output_format=Verdict,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if resp.stop_reason == "refusal" or resp.parsed_output is None:
        raise RuntimeError(f"no verdict (stop_reason={resp.stop_reason})")
    v = resp.parsed_output
    return {
        "relevant": v.relevant,
        "relevance": v.relevance,
        "topics": v.topics,
        "why": v.why + (" [Text truncated: very long bill.]" if truncated else ""),
        "method": "claude",
    }


# Fallback when no Anthropic API key is configured. Deliberately broad.
KEYWORDS = {
    "China / CCP": r"\bchin(a|ese)\b|\bprc\b|chinese communist party|\bccp\b|beijing|people'?s republic",
    "Taiwan / HK / Tibet / Xinjiang": r"taiwan|hong kong|tibet|xinjiang|uyghur|uighur|dalai lama|south china sea",
    "Foreign adversary": r"foreign adversar|countr(y|ies) of concern|foreign entit(y|ies) of concern|covered nation|adversarial (nation|countr)",
    "Allies / region": r"indo-pacific|indo pacific|quad\b|aukus|philippine|pacific island|japan|korea|north korea|asean",
    "Russia / Iran nexus": r"\brussia|\biran\b|\bcuba\b|venezuela",
    "AI / emerging tech": r"artificial intelligence|\bai\b|machine learning|quantum|semiconductor|microelectronic|\bchips?\b|5g|telecommunications equipment|biotechnolog|genomic|lidar|connected vehicle|autonomous vehicle|unmanned aircraft|\bdrones?\b|cloud computing|data center",
    "Critical minerals / supply chains": r"critical mineral|rare earth|lithium|cobalt|graphite|gallium|germanium|supply chain|stockpile|reshor|onshor|domestic manufactur|advanced manufactur|industrial base|competitiveness|active pharmaceutical ingredient|battery|batteries|solar|polysilicon|electric vehicle",
    "Fentanyl / drugs": r"fentanyl|opioid|precursor chemical|xylazine|cartel|transnational criminal|money laundering",
    "Trade": r"tariff|section 301|de minimis|export control|export administration|entity list|anti-?dumping|countervailing|forced labor|trade agreement|most-favored|normal trade relations",
    "Investment / sanctions": r"cfius|foreign investment|outbound investment|sanction|farmland|agricultural land|foreign ownership|beneficial owner",
    "Security / defense": r"national security|national defense|armed forces|military|navy|shipbuild|munition|defense industrial|missile|nuclear|hypersonic|space force|arctic",
    "Cyber / data": r"cyber|hack|espionage|data broker|personal data|data security|social media|tiktok|bytedance|huawei|zte|dji|foreign agent|fara\b|influence operation|disinformation|transnational repression",
    "Research / education": r"research security|confucius|universit(y|ies)|student visa|foreign gift|talent recruitment|intellectual property|\bvisas?\b",
    "Ports / infrastructure / energy": r"\bports?\b|cranes?|maritime|shipping|critical infrastructure|power grid|energy security|pipeline",
    "Global health / aid": r"pandemic|wuhan|biosecurity|biological|foreign assistance|development finance|belt and road|world health organization|united nations",
}


DIRECT_TOPICS = {"China / CCP", "Taiwan / HK / Tibet / Xinjiang", "Foreign adversary"}
STRONG_TOPICS = {"AI / emerging tech", "Critical minerals / supply chains", "Fentanyl / drugs",
                 "Trade", "Investment / sanctions", "Cyber / data"}


def analyze_with_keywords(bill, text):
    haystack = " ".join([bill["title"], bill.get("crs_summary") or "", bill.get("policy_area") or "", text or ""]).lower()
    hits = {}
    for topic, pattern in KEYWORDS.items():
        n = len(re.findall(pattern, haystack))
        if n:
            hits[topic] = n
    china_direct = any(t in hits for t in DIRECT_TOPICS)
    strong = sum(n for t, n in hits.items() if t in STRONG_TOPICS)
    weak = sum(1 for t in hits if t not in STRONG_TOPICS and t not in DIRECT_TOPICS)
    relevant = china_direct or strong >= 2 or (strong >= 1 and weak >= 2)
    relevance = "high" if china_direct else ("medium" if strong >= 4 else ("low" if relevant else "none"))
    topics = sorted(hits, key=hits.get, reverse=True)[:4]
    return {
        "relevant": relevant,
        "relevance": relevance,
        "topics": topics,
        "why": "Keyword match: " + (", ".join(topics) if topics else "none"),
        "method": "keywords",
    }


# ------------------------------------------------------------- weekly run

def build_bill_record(api, b):
    d = api.detail(b)
    sp = sponsor_info(d)
    committees = [c.get("name") for c in api.sub(b, "committees").get("committees", []) if c.get("name")]
    summaries = api.sub(b, "summaries").get("summaries") or []
    crs = re.sub(r"<[^>]+>", " ", summaries[-1].get("text", "")) if summaries else ""
    crs = html.unescape(re.sub(r"\s+", " ", crs)).strip()
    policy_area, subjects = api.tags(b)
    return {
        "key": bill_key(b),
        "congress": b["congress"],
        "type": b["type"].upper(),
        "number": b["number"],
        "label": bill_label(b["type"], b["number"]),
        "title": d.get("title") or b.get("title", ""),
        "introduced": d.get("introducedDate") or b.get("introducedDate"),
        "sponsor": sp["name"],
        "party": sp["party"],
        "state": sp["state"],
        "policy_area": policy_area or (d.get("policyArea") or {}).get("name"),
        "subjects": subjects,
        "committees": committees,
        "crs_summary": crs,
        "link": bill_link(b["congress"], b["type"], b["number"]),
    }


def window_from_args(args):
    if args.start or args.end:
        end = dt.date.fromisoformat(args.end) if args.end else dt.date.today()
        start = dt.date.fromisoformat(args.start) if args.start else end - dt.timedelta(days=6)
        return start, end
    return default_window()


def bills_to_screen(api, start, end, seen, today):
    # After the first run, also look back one extra week for bills that were
    # introduced late Monday and only showed up in the API after the last run.
    scan_start = start - dt.timedelta(days=7) if seen else start
    log(f"Window {start} to {end} (scanning from {scan_start})")
    listed = api.bills_introduced_between(scan_start, end)
    todo = []
    for b in listed:
        k = bill_key(b)
        prior = seen.get(k)
        in_window = b["introducedDate"] >= start.isoformat()
        if prior is None and (in_window or seen):
            todo.append(b)
        elif prior and prior.get("status") == "no_text_retry":
            if (today - dt.date.fromisoformat(prior["first_seen"])).days <= NO_TEXT_RETRY_DAYS:
                todo.append(b)
    log(f"{len(listed)} bills introduced in scan range; {len(todo)} to analyze")
    return sorted(todo, key=lambda x: (x["introducedDate"], x["type"], int(x["number"])))


def cmd_run(args):
    cfg = load_config()
    api = Congress(cfg["congress_api_key"])
    start, end = window_from_args(args)
    seen = load_json(SEEN_PATH, {})
    pending = load_json(PENDING_PATH, {})
    today = dt.date.today()
    todo = bills_to_screen(api, start, end, seen, today)

    import anthropic
    client, model = None, cfg.get("model", "claude-opus-5-5")
    api_key = cfg.get("anthropic_api_key") or os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        client = anthropic.Anthropic(api_key=api_key)
        log(f"Analyzing with Claude ({model})")
    else:
        log("No Anthropic API key configured: using keyword screening (less accurate)")

    flagged = 0
    for i, b in enumerate(todo):
        k = bill_key(b)
        try:
            rec = build_bill_record(api, b)
            text = api.text(b)
            verdict = None
            if client:
                try:
                    verdict = analyze_with_claude(client, model, rec, text)
                except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.NotFoundError) as e:
                    log(f"  Claude unavailable ({e}); using keyword screening for the rest of this run")
                    client = None
                except Exception as e:
                    log(f"  Claude failed on {rec['label']} ({e}); using keywords")
            verdict = verdict or analyze_with_keywords(rec, text)
        except Exception as e:
            log(f"  Error on {k}: {e}")
            continue

        rec.update(verdict)
        rec["has_text"] = bool(text)
        rec["summary"] = purpose_line(text) or NO_TEXT_SUMMARY
        first_seen = (seen.get(k) or {}).get("first_seen", today.isoformat())
        if rec["relevant"]:
            flagged += 1
            rec["decision"] = None
            pending[k] = rec
            seen[k] = {"status": "flagged", "first_seen": first_seen}
        elif not text:
            seen[k] = {"status": "no_text_retry", "first_seen": first_seen}
        else:
            seen[k] = {"status": "not_relevant", "first_seen": first_seen}
        mark = "FLAG" if rec["relevant"] else "    "
        print(f"  [{i + 1}/{len(todo)}] {mark} {rec['label']}: {rec['title'][:80]}", flush=True)
        save_json(SEEN_PATH, seen)
        save_json(PENDING_PATH, pending)

    undecided = sum(1 for r in pending.values() if r.get("decision") is None)
    log(f"Done: {flagged} newly flagged, {undecided} awaiting review")
    if args.no_review:
        return
    if undecided:
        notify(f"{undecided} China-related bills are ready for review")
        serve_review(cfg)
    else:
        notify("No new China-related bills this week")


# ------------------------------------------------- export for the team page

TEAM_FIELDS = ["key", "label", "title", "sponsor", "party", "state", "introduced", "summary", "link",
               "relevance", "why", "has_text", "policy_area", "subjects", "committees"]


def cmd_export(args):
    """Gather this week's bills for the weekly Claude task that fills the
    team page. Writes data/export/:
      manifest.json         window, keyword-flagged keys, every other bill's
                            title and purpose line, and summary updates
      docs/<key>.json       a ready-to-upload team-page record per bill
      texts/<key>.txt       each bill's full text, when published
    """
    cfg = load_config()
    api = Congress(cfg["congress_api_key"])
    start, end = window_from_args(args)
    seen = load_json(EXPORT_SEEN_PATH, {})
    today = dt.date.today()
    todo = bills_to_screen(api, start, end, seen, today)

    if EXPORT_DIR.exists():
        for f in EXPORT_DIR.rglob("*"):
            if f.is_file():
                f.unlink()
    (EXPORT_DIR / "docs").mkdir(parents=True, exist_ok=True)
    (EXPORT_DIR / "texts").mkdir(parents=True, exist_ok=True)

    flagged, others = [], []
    for i, b in enumerate(todo):
        k = bill_key(b)
        try:
            rec = build_bill_record(api, b)
            text = api.text(b)
        except Exception as e:
            log(f"  Error on {k}: {e}")
            continue
        rec.update(analyze_with_keywords(rec, text))
        rec["has_text"] = bool(text)
        rec["summary"] = purpose_line(text) or NO_TEXT_SUMMARY
        if text:
            (EXPORT_DIR / "texts" / f"{k}.txt").write_text(text)
        doc = {f: rec.get(f) for f in TEAM_FIELDS}
        # The weekly Claude task decides what's flagged and fills in why/topics.
        doc.update(status="pending", flagged=False, relevance="none", why="",
                   week_start=start.isoformat(), week_end=end.isoformat(), flagged_on=today.isoformat())
        (EXPORT_DIR / "docs" / f"{k}.json").write_text(json.dumps(doc, indent=2))
        entry = {"key": k, "label": rec["label"], "title": rec["title"], "summary": rec["summary"],
                 "has_text": rec["has_text"], "keyword_topics": rec["topics"]}
        (flagged if rec["relevant"] else others).append(entry)
        first_seen = (seen.get(k) or {}).get("first_seen", today.isoformat())
        seen[k] = {"status": "no_text_retry" if not text else "screened", "first_seen": first_seen}
        print(f"  [{i + 1}/{len(todo)}] {'FLAG' if rec['relevant'] else '    '} {rec['label']}: {rec['title'][:80]}",
              flush=True)

    # Bills already on the team page whose text has come out since.
    updates = []
    for k, info in seen.items():
        if info.get("posted_without_text"):
            c, t, n = k.split("-")
            text = api.text({"congress": int(c), "type": t, "number": n})
            line = purpose_line(text)
            if line:
                updates.append({"key": k, "summary": line})
                (EXPORT_DIR / "texts" / f"{k}.txt").write_text(text)
    save_json(EXPORT_SEEN_PATH, seen)
    manifest = {"week_start": start.isoformat(), "week_end": end.isoformat(), "screened": len(todo),
                "keyword_flagged": flagged, "not_flagged": others, "summary_updates": updates}
    (EXPORT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2))
    log(f"Export done: {len(todo)} bills, {len(flagged)} keyword-flagged, {len(updates)} summary updates")


def cmd_refresh_tags(args):
    """Re-read Congress.gov tags for bills already on the team page (the
    weekly task passes the approved ones, saved by an ArtifactData query with
    out_dir). Writes data/export/tag_updates.json: ready-to-send ArtifactData
    batch writes for bills whose policy area or subjects changed."""
    cfg = load_config()
    api = Congress(cfg["congress_api_key"])
    versions = json.loads(Path(args.versions).read_text()) if args.versions else {}
    writes, checked = [], 0
    for f in sorted(Path(args.docs_dir).rglob("*.json")):
        raw = json.loads(f.read_text())
        doc = raw.get("data", raw)
        key = raw.get("id") or doc.get("key") or f.stem
        version = versions.get(key) or raw.get("version")
        try:
            c, t, n = key.split("-")
            policy_area, subjects = api.tags({"congress": int(c), "type": t, "number": n})
        except Exception as e:
            log(f"  Could not read tags for {key}: {e}")
            continue
        checked += 1
        change = {}
        if policy_area and policy_area != doc.get("policy_area"):
            change["policy_area"] = policy_area
        if subjects != (doc.get("subjects") or []):
            change["subjects"] = subjects
        if "topics" in doc:
            change["topics"] = {"__delete__": True}
        if change:
            w = {"op": "update", "collection": "bills", "doc_id": key, "data": change}
            if version:
                w["if_version"] = version
            writes.append(w)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    (EXPORT_DIR / "tag_updates.json").write_text(json.dumps(writes, indent=2))
    log(f"Tags checked for {checked} bills; {len(writes)} need updating (data/export/tag_updates.json)")


def cmd_sync_seen(args):
    """Cloud runs start from a fresh copy of the repository, so they can't
    remember what earlier runs posted. Before `export`, the task saves the
    team page's recent bills (ArtifactData query with out_dir) and this marks
    them as posted, so they aren't screened again, and so bills posted
    without text get their summary filled in once it's published."""
    seen = load_json(EXPORT_SEEN_PATH, {})
    n = 0
    for f in sorted(Path(args.docs_dir).rglob("*.json")):
        raw = json.loads(f.read_text())
        doc = raw.get("data", raw)
        key = raw.get("id") or doc.get("key") or f.stem
        if key.count("-") != 2:
            continue
        entry = seen.setdefault(key, {"first_seen": doc.get("flagged_on") or dt.date.today().isoformat()})
        entry["status"] = "posted"
        if doc.get("has_text") is False and doc.get("summary") == NO_TEXT_SUMMARY:
            entry["posted_without_text"] = True
        else:
            entry.pop("posted_without_text", None)
        n += 1
    save_json(EXPORT_SEEN_PATH, seen)
    print(f"Marked {n} bills already on the team page as posted")


def cmd_mark_posted(args):
    """Record which bills went onto the team page, so ones posted before
    their text existed get their summary filled in on a later run."""
    seen = load_json(EXPORT_SEEN_PATH, {})
    for k in args.keys:
        doc_path = EXPORT_DIR / "docs" / f"{k}.json"
        has_text = json.loads(doc_path.read_text()).get("has_text") if doc_path.exists() else True
        entry = seen.setdefault(k, {"first_seen": dt.date.today().isoformat()})
        entry["status"] = "posted"
        if has_text:
            entry.pop("posted_without_text", None)
        else:
            entry["posted_without_text"] = True
    for k in args.filled:
        seen.get(k, {}).pop("posted_without_text", None)
    save_json(EXPORT_SEEN_PATH, seen)
    print(f"Recorded {len(args.keys)} posted, {len(args.filled)} filled in")


# ------------------------------------------------------------ spreadsheet

def spreadsheet_path(cfg):
    p = Path(os.path.expanduser(cfg.get("spreadsheet", "US-China Bills.xlsx")))
    return p if p.is_absolute() else HERE / p


def append_to_sheet(cfg, rec):
    path = spreadsheet_path(cfg)
    if path.exists():
        wb = load_workbook(path)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Approved Bills"
        ws.append([c for c, _ in SHEET_COLUMNS])
        for i, (_, width) in enumerate(SHEET_COLUMNS, start=1):
            cell = ws.cell(row=1, column=i)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="9B1B30")
            ws.column_dimensions[cell.column_letter].width = width
        ws.freeze_panes = "A2"

    # Don't add the same bill twice.
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and row[0] == rec["label"] and str(row[5]) == rec["introduced"]:
            return
    ws.append([
        rec["label"],
        rec["title"],
        f"{rec['sponsor']} ({rec['party']}-{rec['state']})",
        rec["party"],
        rec["state"],
        dt.date.fromisoformat(rec["introduced"]),
        rec["summary"],
        rec["link"],
        dt.date.today(),
    ])
    r = ws.max_row
    ws.cell(row=r, column=6).number_format = "yyyy-mm-dd"
    ws.cell(row=r, column=9).number_format = "yyyy-mm-dd"
    ws.cell(row=r, column=8).hyperlink = rec["link"]
    ws.cell(row=r, column=8).style = "Hyperlink"
    for c in (2, 3, 7):
        ws.cell(row=r, column=c).alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(path)


# ------------------------------------------------------------ review page

def notify(message):
    if sys.platform == "darwin":
        subprocess.run(["osascript", "-e",
                        f'display notification "{message}" with title "US-China Bill Watch" sound name "Glass"'],
                       check=False)


def refresh_missing_text(cfg, bills):
    """Fill in the summary for flagged bills whose text has been published
    since they were screened."""
    api = None
    for rec in bills:
        if rec.get("has_text"):
            continue
        api = api or Congress(cfg["congress_api_key"])
        try:
            text = api.text(rec)
        except Exception:
            continue
        line = purpose_line(text)
        if line and rec.get("summary") in (None, "", NO_TEXT_SUMMARY):
            rec["summary"] = line
        rec["has_text"] = bool(text)


def serve_review(cfg):
    lock = threading.Lock()
    port = int(cfg.get("review_port", 8765))
    done = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json"):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/":
                self.send(200, REVIEW_HTML.read_text(), "text/html; charset=utf-8")
            elif self.path == "/api/bills":
                with lock:
                    pending = load_json(PENDING_PATH, {})
                    bills = [r for r in pending.values() if r.get("decision") is None]
                    refresh_missing_text(cfg, bills)
                    save_json(PENDING_PATH, pending)
                rank = {"high": 0, "medium": 1, "low": 2}
                bills.sort(key=lambda r: (rank.get(r.get("relevance"), 3), r["introduced"]))
                self.send(200, json.dumps({"bills": bills, "sheet": str(spreadsheet_path(cfg))}))
            else:
                self.send(404, "{}")

        def do_POST(self):
            # Only accept requests from the review page itself.
            origin = self.headers.get("Origin", "")
            if origin and origin not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
                return self.send(403, "{}")
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/api/decide":
                with lock:
                    pending = load_json(PENDING_PATH, {})
                    rec = pending.get(payload.get("key"))
                    if not rec:
                        return self.send(404, '{"error":"unknown bill"}')
                    if payload.get("summary"):
                        rec["summary"] = payload["summary"].strip()
                    decision = payload.get("decision")
                    if decision == "approve":
                        try:
                            append_to_sheet(cfg, rec)
                        except PermissionError:
                            return self.send(409, '{"error":"Close the spreadsheet in Excel, then try again."}')
                    rec["decision"] = decision
                    rec["decided_on"] = dt.date.today().isoformat()
                    save_json(PENDING_PATH, pending)
                self.send(200, '{"ok":true}')
            elif self.path == "/api/finish":
                self.send(200, '{"ok":true}')
                done.set()
            elif self.path == "/api/open-sheet":
                subprocess.run(["open", str(spreadsheet_path(cfg))], check=False)
                self.send(200, '{"ok":true}')
            else:
                self.send(404, "{}")

    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        # A review page is probably already open from an earlier run.
        webbrowser.open(f"http://127.0.0.1:{port}/")
        return
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/"
    log(f"Review page at {url} (close it with the Finish button)")
    webbrowser.open(url)
    # Stay up until Finish is clicked, or a week passes.
    done.wait(timeout=7 * 24 * 3600)
    server.shutdown()
    log("Review page closed")


def cmd_review(args):
    cfg = load_config()
    pending = load_json(PENDING_PATH, {})
    if not any(r.get("decision") is None for r in pending.values()):
        print("Nothing waiting for review.")
        return
    serve_review(cfg)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="find and screen this week's bills, then open the review page")
    r.add_argument("--start", help="first introduced date to include (YYYY-MM-DD)")
    r.add_argument("--end", help="last introduced date to include (YYYY-MM-DD)")
    r.add_argument("--no-review", action="store_true", help="screen bills but don't open the review page")
    r.set_defaults(func=cmd_run)
    e = sub.add_parser("export", help="gather this week's bills for the team page (used by the Monday Claude task)")
    e.add_argument("--start")
    e.add_argument("--end")
    e.set_defaults(func=cmd_export)
    t = sub.add_parser("refresh-tags", help="re-read Congress.gov tags for bills on the team page")
    t.add_argument("docs_dir", help="folder of documents saved by an ArtifactData query (out_dir)")
    t.add_argument("--versions", help='JSON file mapping each bill key to its database version, e.g. {"119-HR-10981": 5}')
    t.set_defaults(func=cmd_refresh_tags)
    s = sub.add_parser("sync-seen", help="mark bills already on the team page as posted (cloud runs, before export)")
    s.add_argument("docs_dir", help="folder of documents saved by an ArtifactData query (out_dir)")
    s.set_defaults(func=cmd_sync_seen)
    m = sub.add_parser("mark-posted", help="record bills added to the team page")
    m.add_argument("keys", nargs="*", default=[], help="keys of bills just posted")
    m.add_argument("--filled", nargs="*", default=[], help="keys whose missing summary was just filled in")
    m.set_defaults(func=cmd_mark_posted)
    v = sub.add_parser("review", help="reopen the review page for undecided bills")
    v.set_defaults(func=cmd_review)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
