# Submission guide (for me, not the reviewer)

## 1. Before you submit: do these 7 things (about 30 minutes)

1. **Run it yourself** from an empty folder using only the README (this is what the reviewer does and it is 15% of the marks).
2. **Fill in the AI disclosure** in `README.md` ("ADD YOUR OWN LINES HERE") with what you personally checked. Be honest; the brief rewards it.
3. **Read `app.py` once, slowly**, and be able to explain: why `available` is not a column, why the return checks `returned` first, why `day` is a parameter.
4. **Re-run** `python -m pytest -q` and `python scripts/capture_evidence.py` on your own machine so the evidence is yours.
5. **Rename** the zip/folder: `CS_python-backend-engineering_YourName_v1` (replace YourName; the brief and workbook use this name, the kit README says `CS_Track_Wxx_YourName_v1`, so ask your mentor if unsure).
6. **Fix `file-index.csv`:** after opening your shared link in a private window, replace each `TODO` in the Access checked column with the date.
7. **Ask your mentor (one line):** "The brief says a second return must be refused, the kit says returns are idempotent. I refuse with 409 and change nothing. Is that OK?"

## 2. Put it on GitHub

```
cd lending-api
git init
git add .
git commit -m "Lending API: derived availability and overdue"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/lending-api.git
git push -u origin main
```
Create the empty repo on github.com first (New repository, no README). Make it **Public**, or share a private one
with "anyone with the link". Never commit `venv/` or `*.db` (already in `.gitignore`).

## 3. Submit on the internship dashboard

- Paste the GitHub repo link (or a Google Drive folder link set to **Anyone with the link can view**; a locked link is the most common reason a submission comes back).
- Open the link in a private/incognito window to confirm it works.
- Paste this note in the dashboard text box (edit as you like):

> Lending API built with FastAPI and SQLite. Open README.md first. Availability and overdue are never stored; they are derived by queries in app.py on every request. docs/ has the domain diagram, route plan and an evidence log of 23 real request/response cases including every refusal (409 no copies, 404 unknown book, 409 double return, 422 bad input). 23 automated tests pass. I used AI assistance (Claude) for planning and drafting; I ran the setup from a clean folder, ran the tests and the evidence script myself, and checked the code. Evidence limits (single machine, no load testing) are listed at the end of docs/evidence-log.md.

## 4. Checklist the reviewer's marking scheme will look for

| Marks | They look for | Where |
|---|---|---|
| Problem and requirements (20%) | You understood derive-not-store, the 4 rules, the alias decision | README top, docs/domain-diagram.md |
| Core artefact (40%) | Schema, seed, derived queries, correct status codes | schema.sql, seed.py, app.py, docs/route-plan.md |
| Validation and evidence (25%) | expected, actual, captured output, conclusion, and what is NOT proven | docs/evidence-log.md, tests/ |
| Clarity and reproducibility (15%) | Clone, follow README, borrow a book within 10 minutes | README.md |

Stuck? support@careerswami.com. Partial work with a clearly stated blocker scores better than silence.
