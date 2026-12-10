"""Apply verified source scope/edition labels and export coverage metadata."""
from __future__ import annotations
import collections
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def audit():
    data = ROOT / "data"
    manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
    seeds = {r['url']: r for r in json.loads((ROOT / 'sources' / 'seeds.json').read_text(encoding='utf-8'))}
    for r in manifest:
        url = r["url"]
        if url in seeds:
            r['title'] = seeds[url]['title']
        if url.endswith("Graduate_Prospectus.pdf"):
            r.update(scope="graduate", edition="2021 upload; archived", priority="archive", retrieval_eligible=False)
        if url.endswith("UG_Prospectus_2021.pdf"):
            r.update(scope="undergraduate", edition="2021; archived", priority="archive", retrieval_eligible=False)
        if "/2026/12/UG-Prospectus-2026.pdf" in url:
            r.update(scope="undergraduate", edition="2026 (cover visually verified)", priority="primary")
        if r.get("raw_path", "").endswith(".html") and r.get("characters", 0) < 300:
            r["retrieval_eligible"] = False
        if "Student-Handbook-2023-24" in url:
            r["issuing_body"] = "GIK Institute; academic chapter is undergraduate"
    by_id = {r["id"]: r for r in manifest}
    pages = []
    for line in (data / "pages.jsonl").read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        source = by_id[p["source_id"]]
        for field in ("title", "edition", "scope", "priority", "retrieval_eligible"):
            if field in source:
                p[field] = source[field]
        p["pdf_page_number"] = p["page"]
        p["printed_page_number"] = None  # Deliberately not inferred from extraction order.
        pages.append(p)
    (data / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    (data / "pages.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False)+"\n" for p in pages), encoding="utf-8")
    summary = json.loads((data / "summary.json").read_text(encoding="utf-8"))
    summary.update(retrieval_eligible_sources=sum(bool(r.get("retrieval_eligible")) for r in manifest),
                   retrieval_eligible_pages=sum(bool(p.get("retrieval_eligible")) for p in pages),
                   pdf_pages=sum(r.get("page_count",0) for r in manifest))
    (data / "summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    with (ROOT / "sources" / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
        fields=["id","title","url","final_url","edition","scope","priority","status","page_count","characters","sha256","retrieved_at","error"]
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        w.writeheader()
        w.writerows(manifest)
    lines=["# Source collection coverage", "", "Snapshot: 11 December 2026, Asia/Karachi. Publicly accessible sources only.", "",
           f"Attempted **{summary['attempted']}** sources; downloaded **{summary['downloaded']}**, including **{summary['pdfs']} PDFs**. Extracted **{len(pages):,}** page/web records. See `sources/manifest.csv` for exact hashes, editions and failures.", "",
           "## Collection limits", "", "This is a bounded collection, not a claim that every GIKI rule or internal circular is available. Logged-in CMS, student records and individual room-allotment lists are excluded. Image-only pages are flagged and need OCR before they can answer text queries. Google Drive policies discovered on official pages remain links pending separate verification. Thin portal pages are retained as references but excluded from answer retrieval.", "",
           "## Sources", "", "| Source | Edition / scope | Result |", "|---|---|---|"]
    for r in manifest:
        title=r["title"].replace("|","/")
        note=r["status"]
        if r.get("empty_pages"):
            note += f"; {len(r['empty_pages'])} low-text page(s)"
        if r.get("error"):
            note += ": " + r["error"].replace("|","/")
        lines.append(f"| [{title}]({r['url']}) | {r.get('edition','unknown')} / {r.get('scope','general')} | {note} |")
    (ROOT / "docs" / "coverage.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    audit()
