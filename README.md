<p align="center"><img src="docs/banner.svg" alt="GIKI Student Guide — Ask clearly. Find the rule. Follow the source." width="100%" /></p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="Gemini powered" src="https://img.shields.io/badge/AI-Gemini_3.5_Flash--Lite-78DCC2?style=flat-square" />
  <img alt="Source grounded" src="https://img.shields.io/badge/Answers-Source_grounded-C7A65D?style=flat-square" />
  <img alt="License MIT" src="https://img.shields.io/badge/Code-MIT-blue?style=flat-square" />
</p>

<p align="center"><strong>A student information bot that brings GIKI’s handbooks, academic rules and campus guidance into one searchable library.</strong><br/>Probation. Credit hours. Exam policy. Registration. Student life. With a source you can open.</p>

<p align="center"><a href="#get-started">Get started</a> · <a href="docs/coverage.md">Source coverage</a> · <a href="docs/policy-notes.md">Policy conflicts</a> · <a href="docs/architecture.md">How it works</a></p>

---

## Try it online

**[Open GIKI Guide](https://giki-student-guide-ahmed.ahmedabubaker137.chatgpt.site)** — public access, with no ChatGPT login required. The hosted Gemini key stays on the server. [Free API options and limits](docs/api-options.md).

## Why this project exists

Finding an academic rule should not mean searching through hundreds of pages or relying on a screenshot in a group chat. This project collects public GIKI material, preserves its provenance, and helps students ask a question in ordinary English or Roman Urdu.

It is an **independent student project**, with a working localhost browser chat, terminal chatbot and reusable retrieval layer. Messaging integrations are not included yet.

## What you can ask

| Area | Example |
|---|---|
| Academic standing | “What happens after double probation?” |
| Credit load | “Probation mein kitne credit hours le sakta hoon?” |
| Exams and attendance | “What attendance do I need to sit the final?” |
| Courses and grades | “Can I repeat a C-minus course?” |
| Registration | “What is the difference between dropping and withdrawing?” |
| Student services | “Where do I request a transcript or get hostel help?” |
| Financial support | “Where are the scholarship rules for my intake?” |

## Built around evidence

- **Official sources first.** Handbook, prospectuses, calendars, faculty curricula, forms and student-service pages.
- **Citations you can follow.** Answers link to the original page or numbered PDF page.
- **Separate academic levels.** Undergraduate, graduate and faculty sources carry distinct scope labels.
- **Conflicts stay visible.** The bot retrieves companion clauses and flags edition differences.
- **Local search is free.** BM25-style retrieval needs no embedding API or vector database.
- **Keys stay on your machine.** Environment variables only; raw documents and secrets are excluded from Git.
- **A reproducible collection.** Checksums, timestamps, redirects, failures and low-text pages are recorded.

## Get started

Requires **Python 3.10 or newer** and internet access for collecting sources and calling Gemini.

```bash
git clone https://github.com/ahmedabubaker137-a11y/giki-student-guide-bot.git
cd giki-student-guide-bot
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install and collect:

```bash
python -m pip install -r requirements.txt
python scripts/collect_sources.py
python scripts/audit_library.py
```

The collector checks `robots.txt`, waits between requests, downloads bounded public sources and extracts text. Some links may fail or contain images rather than readable text; inspect `docs/coverage.md` and `sources/manifest.csv` after collection. Full documents remain local in `data/`.

### Open the browser UI

After setting `GEMINI_API_KEY` as described below, run:

```bash
python local_web.py
```

Open **http://localhost:8765**. The responsive UI includes suggested questions, undergraduate/graduate selection, clickable citations, a source library and a new-conversation control. The server binds only to this computer. The API key stays in the server environment. Use `--port 8766` to choose another port.

### Try it without a key

```bash
python bot.py --search "What happens after double probation?"
python bot.py --search --scope graduate "graduation CGPA requirements"
python bot.py --search --faculty "FME only" "Mechanical Engineering prerequisites"
```

### Turn on Gemini

Create a key in [Google AI Studio](https://aistudio.google.com/api-keys), then set it in your shell:

```powershell
# Windows PowerShell — replace the placeholder locally
$env:GEMINI_API_KEY = "your_key_here"
$env:GEMINI_MODEL = "gemini-3.5-flash-lite"
python bot.py "Probation mein kitne credit hours allowed hain?"
```

```bash
# macOS / Linux
export GEMINI_API_KEY="your_key_here"
export GEMINI_MODEL="gemini-3.5-flash-lite"
python bot.py "What happens after double probation?"
```

Run `python bot.py` for interactive terminal Q&A. Each question is independent; conversation history is not sent to the API. Add `--json` for machine-readable results. `.env.example` documents the variables; `.env` files are **not loaded automatically**.

## Model choice and free usage

**Gemini 3.5 Flash-Lite** is the default, with minimal thinking and a 1,600-token output limit. Google describes it as a low-latency model for high-throughput use; its [model page](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite) lists free API input/output at the **11 December 2026** snapshot.

Fast mode makes one model request, with a 30-second network timeout, and never falls back to larger models. An explicitly selected larger model can fall back to Flash-Lite. Quota errors stop immediately. No Google Search grounding tool is enabled.

Free-tier quotas vary by project and may change. This code cannot enforce your account’s billing tier: select the Free tier in AI Studio if you require zero API charges. Free-tier submissions can be used by Google to improve its products; ask about public rules and keep personal documents out of prompts. See [pricing](https://aistudio.google.com/docs/pricing) and [rate limits](https://aistudio.google.com/docs/rate-limits).

## The source library

The research includes the **2023–24 Student Handbook**, the **2026 undergraduate prospectus** with its cover visually verified, the **2026–27 academic calendar**, earlier prospectuses, graduate guidance and student services. See the [collection report](docs/coverage.md) for exact counts, missing links and extraction gaps.

| Material | Purpose |
|---|---|
| [Student Handbook 2023–24](https://giki.edu.pk/wp-content/uploads/2023/10/GIK-Institute-Student-Handbook-2023-24-General-Rules-Policies-and-Disicpline.pdf) | Detailed undergraduate and conduct rules; still linked by the live site |
| [UG Prospectus 2026](https://giki.edu.pk/wp-content/uploads/2026/12/UG-Prospectus-2026.pdf) | Newer academic overview and degree curricula |
| [Academic Setup](https://giki.edu.pk/academics/academic-setup/) | Official policy overview |
| [Academic Calendar](https://giki.edu.pk/academics/academic-calendar/) | Current calendar download hub |
| [Admissions & Examinations](https://giki.edu.pk/academics/office-of-admission-examination/) | Records, rechecking and individual academic clarification |
| [Student Affairs](https://giki.edu.pk/academics/student-affairs/) | Student support, hostels and conduct matters |

### An important example: double probation

The handbook has overlapping warning and roll-removal clauses. The 2026 prospectus states removal after two consecutive low-SGPA semesters excluding summer, with a first-two-semesters freshman request route. The bot preserves these qualifications, cites the editions, and refers individual standing decisions to Examinations. See [policy notes](docs/policy-notes.md).

## How it works

```mermaid
flowchart LR
    A[Official GIKI sources] --> B[Collect + hash + extract]
    B --> C[Scoped local source library]
    Q[Student question] --> D[Local retrieval]
    C --> D
    D --> E[Relevant excerpts + policy caveats]
    E --> F[Gemini]
    F --> G[Citation ID check]
    G --> H[Answer + original source links]
```

```text
giki-student-guide-bot/
├── bot.py                    # Retrieval + terminal chatbot
├── local_web.py              # Local browser server
├── web/                      # Responsive HTML/CSS/JS interface
├── scripts/
│   ├── collect_sources.py    # Polite, bounded source collection
│   └── audit_library.py      # Scope labels + coverage report
├── sources/
│   ├── seeds.json            # Curated official source URLs
│   └── manifest.csv          # Collection results and provenance
├── docs/                     # Coverage, policy caveats, architecture
├── tests/                    # Retrieval and Gemini failure handling
└── data/                     # Local PDFs, HTML and extracted pages (ignored)
```

## Validation

```bash
python -m unittest discover -s tests -v
```

Tests cover program separation, archived-source exclusion, paired probation clauses, missing evidence, invalid citations, temporary-model fallback and quota handling. See [validation notes](docs/validation.md) for the actual collection and live API checks performed.

Citation validation checks that an ID exists; it does **not** prove that every generated claim follows from it. PDF tables and reading order can be imperfect. Human review against the current cohort notice is needed before treating this as a production advice service.

## Next milestones

- [x] Official-source research and reproducible collection
- [x] Terminal chatbot with local retrieval and citations
- [x] Edition and program separation, documented policy conflicts
- [ ] Human-reviewed question/answer evaluation set
- [ ] OCR for image-only notices and forms
- [x] Local browser interface with server-side secrets
- [ ] Production hosting or messaging integrations with rate limiting
- [ ] Verified cohort-specific notices and a reviewed refresh workflow

## Contributing

Found a newer circular or a broken link? Add the official URL, issuing office, applicable program/batch, edition/date, and the affected rule. Keep source updates and interpretation changes easy to review. Please exclude transcripts, medical documents, student lists and credentials.

Code is [MIT licensed](LICENSE). GIKI publications remain the property of their original rights holders; the code license does not cover them. This repository provides links and collection tools and does not redistribute the complete publications.
