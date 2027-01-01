#!/usr/bin/env python3
import hashlib, html, json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (compatible; my-feed-collector/1.0)"}

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()

def parse_feed(data, source, category, grade):
    items = []
    root = ET.fromstring(data)
    for node in root.iter("item"):
        def text(tag):
            el = node.find(tag)
            return (el.text or "").strip() if el is not None and el.text else ""
        title, link = html.unescape(text("title")), text("link")
        if not title or not link:
            continue
        items.append({"title": title, "link": link, "source": source,
                      "category": category, "grade": grade,
                      "published": text("pubDate"),
                      "summary": html.unescape(re.sub(r"<[^>]+>", "", text("description")))[:300]})
    return items

def norm_title(t):
    return re.sub(r"[\s\[\]()\-–—|·:：,，.!?\"']", "", t).lower()

def main():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    items, errors = [], []
    feeds = list(cfg["feeds"])
    for t in cfg["topics"] + cfg.get("added", []):
        q = urllib.parse.quote(t["keyword"])
        feeds.append({"name": "Google뉴스:" + t["keyword"], "category": t["category"], "grade": 2,
                      "url": "https://news.google.com/rss/search?q=" + q + "&hl=ko&gl=KR&ceid=KR:ko"})
    for f in feeds:
        try:
            items += parse_feed(fetch(f["url"]), f["name"], f["category"], f["grade"])
        except Exception as e:
            errors.append(f["name"] + ": " + str(e))
    seen, scored = set(), []
    for it in items:
        blob = it["title"] + " " + it["summary"]
        if any(x in blob for x in cfg["exclude"] + cfg.get("sensitive_exclude", [])):
            continue
        key = hashlib.sha1(norm_title(re.sub(r"\s*-\s*[^-]+$", "", it["title"]))[:25].encode()).hexdigest()
        if key in seen:
            continue
        seen.add(key)
        score = it["grade"]
        it["score"] = score
        it["id"] = key[:12]
        scored.append(it)
    scored.sort(key=lambda x: -x["score"])
    by_cat = {}
    for it in scored:
        by_cat.setdefault(it["category"], []).append(it)
    top, limit = [], cfg["max_items"]
    while len(top) < limit and any(by_cat.values()):
        for cat in list(by_cat):
            if by_cat[cat] and len(top) < limit:
                top.append(by_cat[cat].pop(0))
    def pub_ts(it):
        try:
            return parsedate_to_datetime(it["published"]).timestamp()
        except Exception:
            return 0
    top.sort(key=pub_ts, reverse=True)
    if not top:
        print("0건 발행 방지: 선정 결과 없음, 기존 파일 유지", file=sys.stderr)
        return 1
    random_pool = []
    for f in cfg["random_feeds"]:
        try:
            random_pool += parse_feed(fetch(f["url"]), f["name"], f["category"], f["grade"])
        except Exception as e:
            errors.append(f["name"] + ": " + str(e))
    news_items, seen_n = [], set()
    for f in cfg.get("news_feeds", []):
        try:
            for it in parse_feed(fetch(f["url"]), f["name"], f["category"], f["grade"]):
                key = hashlib.sha1(norm_title(it["title"])[:40].encode()).hexdigest()
                if key in seen_n or "[부고]" in it["title"]: continue
                seen_n.add(key); it["id"] = key[:12]; it["score"] = f["grade"]
                news_items.append(it)
        except Exception as e:
            errors.append(f["name"] + ": " + str(e))
    news_items.sort(key=lambda x: -x["score"])
    today = datetime.now(KST).strftime("%Y-%m-%d")
    for it in random_pool:
        it["id"] = hashlib.sha1(("random:" + it["title"] + it["link"]).encode()).hexdigest()[:12]
    random_pool.sort(key=lambda x: hashlib.sha1((today + x["title"]).encode()).hexdigest())
    out = {"updated_at": datetime.now(KST).isoformat(timespec="seconds"),
           "topics": [t["keyword"] for t in cfg["topics"] + cfg.get("added", [])],
           "items": top, "news": news_items[:20], "random": random_pool[:4], "errors": errors}
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/latest.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("수집 %d건 -> 선정 %d건, 랜덤 풀 %d건, 실패 피드 %d개" % (len(items), len(top), len(random_pool), len(errors)))
    for e in errors:
        print("  실패:", e)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
