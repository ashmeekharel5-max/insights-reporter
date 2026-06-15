# AI-Powered Data Insights Reporter

Ask plain-English questions about any CSV dataset. Claude translates your question into SQL, runs it, and explains the results — no SQL knowledge needed.

Built as a practical tool for nonprofit program staff and public-sector teams who work with structured data but don't have a technical background.

---

## What it does

1. Loads any CSV into an in-memory SQLite database
2. Accepts a plain-English question from the user
3. Sends the question + table schema to Claude, which writes the SQL
4. Executes the query
5. Sends the results back to Claude for a plain-English summary
6. Displays both the raw results and the summary

---

## Setup

```bash
pip install anthropic pandas
export ANTHROPIC_API_KEY=your_key_here
```

---

## Usage

**Interactive mode** (ask multiple questions):
```bash
python insights_reporter.py --file your_data.csv
```

**Single-question mode** (good for demos or scripts):
```bash
python insights_reporter.py --file your_data.csv --question "Which county had the highest number of cases in 2023?"
```

---

## Example

Using a public health dataset (e.g. CDC county-level data):

```
Your question: Which state had the most reported cases last year?

SQL: SELECT state, SUM(cases) as total_cases FROM data WHERE year = 2023 GROUP BY state ORDER BY total_cases DESC LIMIT 1

Results:
   state  total_cases
 Florida       482910

Summary: Florida reported the highest number of cases in 2023 with 482,910 total — 
roughly 18% more than the next highest state. This may reflect both population size 
and reporting completeness.
```

---

## Who this is for

Program managers, case workers, and operations staff at nonprofits or government agencies who need quick answers from their data without waiting on a data team.

---

## What I'd do differently / next steps

- Add support for multi-table joins (multiple CSV files)
- Build a simple web UI using Streamlit so non-technical users don't need a terminal
- Add query validation to catch hallucinated column names before executing
- Cache schema + recent queries to reduce API calls on repeated questions
- Log questions and answers for audit trails (important in regulated sectors)

---

## Tech stack

- Python 3.9+
- [Anthropic Python SDK](https://github.com/anthropic/anthropic-sdk-python) — Claude API
- SQLite (in-memory, via Python stdlib)
- pandas — CSV loading and result formatting
