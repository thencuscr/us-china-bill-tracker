# US-China Bill Watch

Every Monday this program checks Congress.gov for bills introduced from the previous Tuesday through Monday, reads each bill's text, and flags anything relevant to U.S.-China relations. It's set to cast a wide net (AI, chips, critical minerals, fentanyl, trade, Taiwan, foreign adversaries, and so on). A review page then opens in your browser so you can approve or deny each bill. Approved bills go into `US-China Bills.xlsx`.

## Team page (current setup)

- **Team page:** https://claude.ai/artifact/9SkspfwwQaT8ZzUfLGVZmS. Teammates approve or deny flagged bills there and download approved bills as a spreadsheet. Share it from the page's Share menu.
- **Checks:** two scheduled Claude tasks, "U.S.-China Bill Watch (Monday 12pm ET)" and "(Tuesday 10am ET)", run `bill_watch.py export`, screen the bills, post every bill to the page (flagging the relevant ones), and refresh Congress.gov policy area and subject tags on approved bills (`bill_watch.py refresh-tags`). They run from the Claude desktop app on the Mac's local time (set for Central time); if the app is closed, a task runs when the app next opens. No Anthropic API key is needed.
- The older local review page (`bill_watch.py run` / `review`) and `setup_schedule.sh` still work but are no longer scheduled.

## Local version (older)

### One-time setup

1. Open `config.json` and paste an Anthropic API key into `anthropic_api_key`. You can create one at console.anthropic.com. With a key, Claude reads each bill and writes the one-sentence summary. Without one, the program falls back to keyword matching, which is less accurate and uses the bill title as the summary.
2. Run the setup script once. It installs what's needed and schedules the check for every Monday at 12:00 PM:

   ```
   ./setup_schedule.sh
   ```

## Using it

- **Monday:** you get a notification, and the review page opens. Click **Approve** or **Deny** on each bill. You can edit the summary before you approve. Click **Finish** when you're done.
- **Reopen the review later:** `.venv/bin/python bill_watch.py review`
- **Run it now by hand:** `.venv/bin/python bill_watch.py run`
- **Check accuracy against China & the Hill:** `.venv/bin/python check_against_newsletter.py` screens every bill linked in the last 12 newsletter issues and lists any the tracker would miss.
- **Check a specific range:** `.venv/bin/python bill_watch.py run --start 2026-11-03 --end 2026-11-16`

## Good to know

- Congress.gov often publishes a bill's full text a few days after it's introduced. When the text isn't out yet, the bill is judged on its title and details. If it looks irrelevant, it's checked again in later weeks once the text is posted (for up to three weeks).
- Bills introduced late on Monday may not appear in the API until Tuesday. They're picked up the following week.
- Each bill is screened only once. Your approve/deny decisions are kept in `data/`.
- Close the spreadsheet in Excel before you approve bills. Excel locks the file while it's open.
- To stop the Monday schedule: `launchctl unload ~/Library/LaunchAgents/org.uschina.billwatch.plist`
