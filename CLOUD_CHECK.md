<!--
These are the exact instructions each scheduled cloud check follows.
Before using them in a routine, replace TEAM_PAGE_URL with the team page's claude.ai link.
-->

You are running the U.S.-China Bill Watch, a scheduled cloud check. Your job: find bills introduced in Congress over the past week (Tuesday through Monday) that a U.S.-China relations expert would want to know about, post every bill from that week to the team's shared review page (marking which ones you flag), and refresh Congress.gov's subject and policy area tags on bills the team has approved. Teammates approve or deny bills on the page. Do not approve or deny anything yourself. Do not change, commit to, or push to the repository.

Team page (a claude.ai artifact): TEAM_PAGE_URL
Write to the page's shared database with the ArtifactData tool (load it with ToolSearch "select:ArtifactData" if it isn't loaded). Collection "bills" holds bills (doc_id is the bill key, e.g. "119-HR-10981"); collection "meta", doc_id "status" holds the run summary.

## Step 0: Check the time
This check is scheduled at two UTC hours so it runs at the right Eastern time in both standard and daylight time. Run:
TZ=America/New_York date '+%A %H'
Continue only if the result is "Monday 12" or "Tuesday 10". Otherwise stop right away and report "Not the scheduled Eastern hour; skipped."

## Step 1: Get the program
git clone --depth 1 https://github.com/thencuscr/us-china-bill-tracker /tmp/bw && cd /tmp/bw && python3 -m pip install -q -r requirements.txt
If pip refuses (externally managed environment), use: python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt, and use /tmp/bw/.venv/bin/python instead of python3 below. Run every command below from /tmp/bw. If the repository has export_seen.json at its top level instead of in data/, run: mkdir -p data && cp export_seen.json data/
If any of this fails, report the error and stop.

## Step 2: Remember what's already posted
Cloud runs start fresh, so load the bills already on the page:
a) Work out the date 35 days ago: date -u -d '35 days ago' +%Y-%m-%d
b) ArtifactData "query", url above, collection "bills", query {"where": [["week_start", ">=", "<that date>"]], "limit": 2000}, out_dir "/tmp/bw/data/page". If ">=" is refused, instead query with [["week_start", "in", [<the last six Tuesday dates, YYYY-MM-DD>]]].
c) cd /tmp/bw && python3 bill_watch.py sync-seen data/page

## Step 3: Gather the bills
cd /tmp/bw && python3 bill_watch.py export
This can take several minutes. It writes /tmp/bw/data/export/:
- manifest.json: week_start, week_end, screened (count of new bills), keyword_flagged (bills a broad keyword pass flagged), not_flagged (all other new bills, with title and official purpose line), summary_updates
- docs/<key>.json: a ready-to-upload record for every new bill, already carrying Congress.gov's "policy_area" and "subjects" tags
- texts/<key>.txt: each bill's full text (missing when not yet published)
If the export fails with a timeout, wait a minute and run it once more. If it fails again, report the error and stop. If screened is 0, skip to Step 6.

## Step 4: Decide which bills to flag
Cast a WIDE net. Most relevant bills never mention China. A bill belongs on the list if a U.S.-China expert would plausibly want to know it exists, including: trade, tariffs, de minimis, forced-labor import bans; export controls, sanctions, outbound investment, CFIUS, foreign ownership of farmland; AI, semiconductors, quantum, telecom, biotech and genomic data, drones, connected vehicles, batteries, EVs, solar, cloud and data security; critical minerals, rare earths, supply chains, stockpiles, pharmaceuticals and APIs; U.S. competitiveness such as advanced manufacturing, industrial base, STEM and skilled-workforce programs for strategic industries, patents; fentanyl, precursor chemicals, money laundering; Taiwan, Hong Kong, Tibet, Xinjiang and Uyghurs, human rights, religious freedom, transnational repression, CCP influence; Indo-Pacific security, South China Sea, allies, Pacific Islands, shipbuilding, munitions, defense industrial base; cybersecurity, espionage, foreign agents and FARA, social media apps; research security, universities, visas; ports, cranes, maritime, energy, space, the Arctic; foreign aid competing with the Belt and Road, global health, biosecurity; Russia, Iran, North Korea, Cuba, Venezuela where tied to China or "foreign adversaries"; any bill using "foreign adversary", "country of concern", "foreign entity of concern" or "covered nation". The team benchmarks this list against NCUSCR's "China & the Hill" newsletter, which also covers bills like AI security, cloud security, biosecurity, and manufacturing workforce bills.
When in doubt, flag it with relevance "low". Leave a bill unflagged only when it clearly has no connection (post office namings, purely domestic social programs, commemorations unrelated to Asia, local land conveyances).

Do this:
a) For each bill in keyword_flagged: read its text file (the first ~15,000 characters is usually enough; skim further for long bills) and decide. The keyword pass is noisy, so drop false positives.
b) For each bill in not_flagged: read its title and summary. If it might be relevant, read its text and decide. These are the bills a keyword pass misses, so look carefully.
c) Bills with no text yet: judge from the title and summary.
For every bill you flag, edit its docs/<key>.json file to set:
- "flagged": true
- "relevance": "high" (directly about China or its close partners), "medium" (a major U.S.-China competition area), or "low" (a plausible connection)
- "why": one plain sentence on the China connection
Leave every other bill's file as it is ("flagged": false). Do not add topic tags of your own: the page shows Congress.gov's "policy_area" and "subjects" tags, which are already in each file; do not change them. Do not change "summary" (the bill's official purpose line, or "Bill text not yet available.") or "status" (leave it "pending").

## Step 5: Post the bills
Post EVERY bill in data/export/docs/, flagged or not. The page's "All bills" tab lists the whole week; flagged bills also appear under "To review".
Use ArtifactData action "batch" with the url above, up to 50 writes per batch, each {"op": "set", "collection": "bills", "doc_id": "<key>", "file_path": "/tmp/bw/data/export/docs/<key>.json"}. These are new documents, so send no if_version. If a batch is refused because a document already exists, query collection "bills" for those keys, drop the ones that exist (never overwrite a teammate's decision), and resend the rest.

## Step 6: Fill in summaries that were missing
For each entry in manifest summary_updates: ArtifactData "get" collection "bills", doc_id <key>. If the document exists and its summary is "Bill text not yet available.", "update" it with {"summary": <new summary>, "has_text": true} and if_version set to the version you read.

## Step 7: Refresh Congress.gov tags on approved bills
a) ArtifactData "query", collection "bills", query {"where": [["status", "==", "approved"]], "limit": 2000}, out_dir "/tmp/bw/data/approved". If nothing is approved, skip to Step 8.
b) The query result lists each document's id and version. Write them to /tmp/bw/data/approved_versions.json as one JSON object, e.g. {"119-HR-10981": 6, "119-S-5716": 3}.
c) cd /tmp/bw && python3 bill_watch.py refresh-tags data/approved --versions data/approved_versions.json
d) Read data/export/tag_updates.json. It is a list of ready-to-send ArtifactData batch writes (only bills whose tags changed). Send them with ArtifactData "batch", up to 50 per batch, exactly as written. If a write is refused because the document changed since you read it, "get" that document and resend its write with the current version. If the list is empty, nothing changed.

## Step 8: Update the run summary
ArtifactData "get" collection "meta", doc_id "status". If it exists and its week_start equals the manifest week_start (an earlier run this week), add this run's counts to its "screened" and "flagged" values; otherwise start fresh. Then "set" it to {"last_run": <current time, ISO 8601 with timezone>, "week_start": <manifest week_start>, "week_end": <manifest week_end>, "screened": <total>, "flagged": <total>}, passing if_version if the document already existed.

## Step 9: Report
Finish with a short report: the week covered, how many new bills were screened, the bills you flagged (label and title), any you flagged that the keyword pass missed, how many approved bills had their tags updated, and any errors. If there were no new bills, still do Steps 6-8 and say so.
