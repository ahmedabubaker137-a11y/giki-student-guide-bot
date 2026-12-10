"""Collect public GIKI sources, preserving provenance and extraction failures.

Run from anywhere: python scripts/collect_sources.py
Requires pypdf; all networking and HTML parsing use Python's standard library.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = "GIKIStudentGuideResearch/0.1"
MAX_BYTES = 35 * 1024 * 1024
BLOCKS = {"div", "p", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "table"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.tags = []
        self.all_text, self.main_text, self.title, self.links = [], [], [], []
        self.link = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        inherited = self.stack[-1] if self.stack else (False, False, False)
        blocked = inherited[0] or tag in {"script", "style", "nav", "footer", "header", "noscript", "svg"}
        cls = attrs.get("class", "")
        blocked = blocked or "footer-wrapper" in cls or "kingster-navigation" in cls
        main = inherited[1] or "kingster-page-wrapper" in cls or tag in {"main", "article"}
        title = inherited[2] or tag == "title"
        if tag not in VOID:
            self.stack.append((blocked, main, title))
            self.tags.append(tag)
        if tag == "a":
            self.link = [attrs.get("href", ""), []]
        if tag in BLOCKS and not blocked:
            self.all_text.append("\n")
            if main:
                self.main_text.append("\n")

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            self.links.append((self.link[0], " ".join(self.link[1])))
            self.link = None
        if tag not in VOID and tag in self.tags:
            index = len(self.tags) - 1 - self.tags[::-1].index(tag)
            del self.tags[index:]
            del self.stack[index:]
        if tag in BLOCKS:
            self.all_text.append("\n")
            self.main_text.append("\n")

    def handle_data(self, text):
        blocked, main, title = self.stack[-1] if self.stack else (False, False, False)
        if title:
            self.title.append(text)
        if self.link:
            self.link[1].append(text.strip())
        if not blocked:
            self.all_text.append(text + " ")
            if main:
                self.main_text.append(text + " ")

    def text(self):
        raw = "".join(self.main_text) if len("".join(self.main_text).strip()) > 30 else "".join(self.all_text)
        return "\n".join(s for line in raw.splitlines() if (s := re.sub(r"\s+", " ", line).strip()))

def normalize(url):
    u = urllib.parse.urlsplit(url)
    scheme = "https" if u.scheme == "http" and u.netloc.lower() in {"giki.edu.pk", "beta.giki.edu.pk"} else u.scheme
    return urllib.parse.urlunsplit((scheme, u.netloc.lower(), u.path, u.query, ""))

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html,application/pdf,*/*;q=0.1"})
    with urllib.request.urlopen(req, timeout=40) as res:
        payload = res.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise ValueError("Source exceeds 35 MiB collection limit")
        return payload, res.geturl(), dict(res.headers), res.status

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def collect(args):
    from pypdf import PdfReader
    out = ROOT / "data"
    for folder in ("raw", "text"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    seeds = json.loads((ROOT / "sources" / "seeds.json").read_text(encoding="utf-8"))
    queue, seen, records, documents, discovered = list(seeds), set(), [], [], []
    if args.resume and (out / "manifest.json").exists():
        records = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        seen = {r["url"] for r in records}
        if (out / "pages.jsonl").exists():
            documents = [json.loads(line) for line in (out / "pages.jsonl").read_text(encoding="utf-8").splitlines()]
        if (out / "discovered_links.json").exists():
            discovered = json.loads((out / "discovered_links.json").read_text(encoding="utf-8"))
    robots = {}
    for item in queue:
        item.setdefault("depth", 0)
    while queue and len(records) < args.limit:
        item = queue.pop(0)
        url = normalize(item["url"])
        if url in seen:
            continue
        seen.add(url)
        host = urllib.parse.urlsplit(url).netloc
        if host not in {"giki.edu.pk", "beta.giki.edu.pk"}:
            continue
        sid = "giki-" + hashlib.sha256(url.encode()).hexdigest()[:12]
        record = dict(item, id=sid, url=url, retrieved_at=datetime.now(timezone.utc).isoformat(), status="pending")
        try:
            if host not in robots:
                robot_url = f"https://{host}/robots.txt"
                rp = urllib.robotparser.RobotFileParser(robot_url)
                try:
                    data, _, _, _ = fetch(robot_url)
                    rp.parse(data.decode("utf-8", errors="replace").splitlines())
                    robots[host] = rp
                    (out / f"robots-{host}.txt").write_bytes(data)
                except urllib.error.HTTPError as e:
                    if e.code not in (404, 410):
                        raise RuntimeError(f"robots.txt unavailable: HTTP {e.code}") from None
                    robots[host] = None
            if robots[host] and not robots[host].can_fetch(AGENT, url):
                record["status"] = "robots_disallowed"
                records.append(record)
                continue
            payload, final_url, headers, status = fetch(url)
            is_pdf = payload.startswith(b"%PDF-")
            record.update(final_url=final_url, http_status=status, content_type=headers.get("Content-Type", ""),
                          sha256=hashlib.sha256(payload).hexdigest(), bytes=len(payload),
                          last_modified=headers.get("Last-Modified"), etag=headers.get("ETag"))
            extension = "pdf" if is_pdf else "html"
            raw_path = out / "raw" / f"{sid}.{extension}"
            raw_path.write_bytes(payload)
            record["raw_path"] = str(raw_path.relative_to(ROOT)).replace("\\", "/")
            page_texts = []
            if is_pdf:
                reader = PdfReader(io.BytesIO(payload))
                page_texts = [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
                record["page_count"] = len(page_texts)
            else:
                page = Page()
                page.feed(payload.decode("utf-8", errors="replace"))
                record["page_title"] = "".join(page.title).split(" - Ghulam Ishaq")[0].strip()
                page_texts = [(None, page.text())]
                for href, label in page.links:
                    link = normalize(urllib.parse.urljoin(final_url, href))
                    combined = f"{link} {label}"
                    if not href or not link.startswith("https://"):
                        continue
                    if re.search(r"handbook|prospectus|calendar|curricul|policy|policies|form|joining|scholarship|clearance|complaint", combined, re.I):
                        discovered.append({"url": link, "label": label, "discovered_from": url})
                    # Follow relevant linked PDF files, not general news, names, CVs, or individual student rosters.
                    relevant = re.search(r"handbook|prospectus|calendar|curricul|policy|policies|intern|withdraw|registration|recheck|clearance|joining|refund|scholarship|financial|plagiarism|harassment|complaint", combined, re.I)
                    excluded = re.search(r"room.*allot|allot.*list|cv[-_.]|promotion|audit.report|accounts.2020", combined, re.I)
                    if item.get("depth", 0) < 1 and urllib.parse.urlsplit(link).netloc == "giki.edu.pk" and re.search(r"\.pdf(?:\?|$)", link, re.I) and relevant and not excluded:
                        queue.append({"url": link, "title": label or urllib.parse.unquote(link.rsplit("/", 1)[-1]),
                                      "scope": item.get("scope", "general"), "topics": item.get("topics", []),
                                      "edition": "not verified", "priority": "supporting", "depth": 1, "discovered_from": url})
            record["status"] = "ok"
            record["characters"] = sum(len(t) for _, t in page_texts)
            record["empty_pages"] = [n for n, t in page_texts if len(t.strip()) < 50]
            record["retrieval_eligible"] = record.get("priority") != "archive" and record["characters"] >= 100
            joined = "\n\n".join(f"=== PDF PAGE {n} ===\n{t}" if n else t for n, t in page_texts)
            text_path = out / "text" / f"{sid}.txt"
            text_path.write_text(joined, encoding="utf-8")
            record["text_path"] = str(text_path.relative_to(ROOT)).replace("\\", "/")
            for number, text in page_texts:
                documents.append({"source_id": sid, "title": record["title"], "url": url, "final_url": final_url,
                                  "page": number, "citation_url": final_url + (f"#page={number}" if number else ""),
                                  "edition": record.get("edition", "not verified"), "scope": record.get("scope", "general"),
                                  "priority": record.get("priority", "supporting"), "retrieval_eligible": record["retrieval_eligible"],
                                  "retrieved_at": record["retrieved_at"], "text": text})
            print(f"OK {len(records)+1:02d} {record['title'][:65]} ({record['characters']:,} chars)", flush=True)
        except Exception as exc:
            record.update(status="failed", error=f"{type(exc).__name__}: {exc}")
            print(f"FAIL {url}: {record['error']}", flush=True)
        records.append(record)
        write_json(out / "manifest.json", records)
        time.sleep(args.delay)
    write_json(out / "manifest.json", records)
    write_json(out / "discovered_links.json", list({d["url"]: d for d in discovered}.values()))
    with (out / "pages.jsonl").open("w", encoding="utf-8") as f:
        for doc in documents:
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")
    with (ROOT / "sources" / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["id", "title", "url", "final_url", "edition", "scope", "priority", "status", "page_count", "characters", "sha256", "retrieved_at", "error"]
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    summary = {"retrieved_on": datetime.now(timezone(timedelta(hours=5))).date().isoformat(), "display_timezone": "Asia/Karachi", "attempted": len(records),
               "downloaded": sum(r["status"] == "ok" for r in records), "failed": sum(r["status"] == "failed" for r in records),
               "pdfs": sum(r.get("raw_path", "").endswith(".pdf") for r in records), "page_records": len(documents),
               "characters": sum(r.get("characters", 0) for r in records), "queued_not_attempted": len(queue)}
    write_json(out / "summary.json", summary)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=85)
    parser.add_argument("--delay", type=float, default=0.4)
    parser.add_argument("--resume", action="store_true", help="Keep existing source snapshots and collect new seeds only")
    collect(parser.parse_args())
