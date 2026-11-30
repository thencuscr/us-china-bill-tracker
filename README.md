# U.S.-China Bill Watch

> **Taking this over? Start with [HANDOFF.md](HANDOFF.md).** It's a plain-English guide; no coding needed.

Twice a week, this program finds the bills introduced in Congress over the past week (Tuesday through Monday) and checks them for relevance to U.S.-China relations. It casts a wide net: trade, export controls, AI, chips, critical minerals, fentanyl, Taiwan, foreign adversaries, and more. Every bill is posted to a shared team page (a claude.ai artifact), with the relevant ones flagged. Teammates approve or deny the flagged bills there and download the approved ones as a spreadsheet.

## How it works

- **Checks:** Monday at 12pm Eastern and Tuesday at 10am Eastern. Both checks cover the same Tuesday-to-Monday week. The Tuesday check picks up bills that weren't in Congress.gov's data yet on Monday.
- **Each check, Claude:**
  1. runs `python bill_watch.py export`, which pulls the week's bills, their text, sponsors and Congress.gov tags;
  2. reads the bills and flags the relevant ones;
  3. posts every bill to the team page's shared list;
  4. fills in summaries for bills whose text has since been published;
  5. refreshes Congress.gov's policy area and subject tags on approved bills (`python bill_watch.py refresh-tags`).
- **Summaries** are each bill's official purpose line, for example "To encourage, enhance, and integrate Green Alert plans throughout the United States, and for other purposes." If the text isn't published yet, the summary reads "Bill text not yet available." It is filled in later.
- **Tags** come from Congress.gov. A bill's policy area usually appears within days. Legislative subjects can take weeks or months.

## Files

| File | What it is |
| --- | --- |
| `bill_watch.py` | The program. `export`, `mark-posted` and `refresh-tags` are the commands the checks use. |
| `team_page.html` | The team page, published as a claude.ai artifact. |
| `check_against_newsletter.py` | Checks the tracker against bills linked in NCUSCR's "China & the Hill" newsletter. |
| `requirements.txt` | Python packages: `pip install -r requirements.txt` |
| `config.json` | Settings, including the Congress.gov API key. |
| `config.example.json` | Settings template without a key. |
| `export_seen.json` | Bills posted before the move to the cloud. Cloud checks also read the team page itself to avoid reposting. |
| `HANDOFF.md` | Plain-English handoff guide for a new owner. |
| `SETUP_FOR_CLAUDE.md` | Setup steps for Claude to follow when someone takes over. |
| `CLOUD_CHECK.md` | The exact instructions each scheduled cloud check follows. |
| `review.html` | An older local review page (`bill_watch.py run`). Not used by the checks. |

## Congress.gov API key

The program needs a free Congress.gov API key. The team's key is in `config.json`, so the checks work as soon as they copy this repository. **Keep this repository private**, because anyone who can see it can use the key.

If the key ever leaks or stops working, get a new free key at api.congress.gov and replace the one in `config.json`. You can also set a `CONGRESS_API_KEY` environment variable, which overrides the file.

No Anthropic API key is needed. Claude does the reading during the scheduled checks.
