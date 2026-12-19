# 💳 Expense Dashboard

A beautiful, interactive expense dashboard that reads your Google Sheets CSV and
visualises your spending with charts, filters, and balance summaries.

---

## Quick Start

### 1. Create the venv (one time, on any Mac)
The venv itself cannot be copied between machines or committed to Git.
`setup.sh` rebuilds it anywhere with the right Python (3.12) and all
dependencies from `requirements.txt`:

```bash
brew install uv   # only if uv is missing
bash setup.sh
```

### 2. Run the server
```bash
source .venv/bin/activate
python app.py
```

### 3. Open in browser
Navigate to: **http://localhost:5001**

To stop: `Ctrl+C`, then `deactivate` to leave the venv.

---

## Exporting from Google Sheets

1. Open your expense spreadsheet in Google Sheets
2. Click **File → Download → Comma Separated Values (.csv)**
3. Save the file anywhere on your computer
4. Drag & drop it onto the dashboard (or click to browse)

---

## Expected Columns

The dashboard auto-detects column names — they can be in any order and any
capitalisation. It looks for columns matching these fields:

| Field         | Examples of accepted column names                          |
|---------------|------------------------------------------------------------|
| Expense Name  | `Name`, `Description`, `Item`, `Expense Name`             |
| Amount        | `Amount`, `Cost`, `Price`, `Total`                        |
| Category      | `Category`, `Cat`, `Type`, `Expense Type`                 |
| Paid By       | `Paid By`, `Who Paid`, `Payer`                            |
| Whose Expense | `Whose Expense`, `Beneficiary`, `For`, `Owner`            |
| Date          | `Date`, `Expense Date`, `When`                            |
| Trip          | `Trip`, `Trip Name`, `Associated Trip`, `Event`           |

After uploading, columns are mapped automatically (e.g. `Card` → Paid By,
`Who's expense was it` → Whose Expense). A manual mapping screen only appears if
the Expense Name or Amount column can't be found.

Default monthly budgets live in `budgets.json` — edit it and reload the page.

---

## Features

- **Drag & drop CSV upload** — works with any Google Sheets export
- **Smart column auto-detection** — handles varied naming conventions
- **Summary stats** — total spent, transaction count, average, largest expense
- **4 interactive charts:**
  - Category breakdown (donut)
  - Monthly spending trend (line)
  - Trip breakdown (horizontal bar)
  - Paid-by breakdown (bar)
- **Balance summary** — who paid vs. whose expense, net balance per person
- **Filterable table** — search, filter by category/trip/person, sort any column
- **Pagination** — handles large datasets smoothly

---

## File Structure

```
expense-dashboard/
├── app.py              ← Flask backend (runs the server)
├── requirements.txt    ← Python dependencies
├── README.md           ← This file
└── templates/
    └── index.html      ← Full frontend (HTML + CSS + JS)
```

## Income & Overview tab

Upload an income CSV (`Date, Type of Income, Person, Amount, Source`) alongside
the expenses CSV — either one is optional. The landing **Overview** tab shows
income, expenses, investment and savings per month or per year, with a
green/red status. **Savings = income − expenses − investments**; green when ≥ 0.
Investments are expenses whose category matches a keyword in `config.json`
(e.g. "Investments", "Stocks", "401k") — edit that file to match your categories.
The **Expenses** tab is the original dashboard.

## Auto-loading from `artifacts/`

Drop your expenses and income CSVs (any filenames) into the `artifacts/` folder
and they load automatically on startup — the app works out which is which from
the column headers. The whole folder is git-ignored, so your data is never
committed. Manual upload still works via “Upload New CSVs”.

---

## Analysis tab: cheapest price per unit (receipts)

Drop grocery receipt photos (`.jpg`, `.png`, `.heic`, …) or PDFs into the `receipts/` folder next to `artifacts/`.
Only the OCR cache inside it (`receipts/.cache/`) is git-ignored; `artifacts/` is never uploaded. Open the **Analysis** tab, search for an item
(e.g. *orange*) and see every store you bought it from, ranked by price per lb / gal / each, with the receipt photo.

No LLM is involved and nothing leaves your computer. Each photo is cut out of its background, read by a local OCR
engine (RapidOCR; Tesseract is used as a backup), and the readings vote line by line. A result is accepted when the
items add up to the receipt's own subtotal. Items are named by rules in `grocery_catalog.json` (add aliases there to
teach it new items or stores).

Dependencies (including `pillow-heif` for iPhone HEIC photos) are installed by `bash setup.sh` — see Quick Start.
Optional extras: `pypdf` (PDF receipts) and `pytesseract` + `brew install tesseract` (an extra backup reader).

If OCR looks wrong (items do not add up, names merged with weights), the app auto-repairs the text and
saves a `<photo>.txt` beside the receipt; a hand-written `.txt` is never overwritten. You can also run
`python fix_receipts.py` from the terminal to check all receipts.

- OCR results are cached in `receipts/.cache/`, so each photo is only read once.
- A misread receipt? Put a `.txt` with the same name beside it and fix the text; it overrides the OCR.
- The tab warns when a receipt's items don't add up to its subtotal.
