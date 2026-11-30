# Setup instructions for Claude

**Humans: you don't need to read this file.** Follow [HANDOFF.md](HANDOFF.md). This file is written for Claude. Your teammate's Claude reads it when they ask it to set up the Bill Watch.

---

You are setting up the U.S.-China Bill Watch for a new owner: the person you are talking to. They may have no technical background. Explain what you're doing in plain words, one short line per step, and don't show them code unless they ask.

The Bill Watch has three parts:
1. **A team page.** This is a claude.ai artifact whose source is `team_page.html` in this repository. It has a shared database: collection `bills` (one document per bill, doc_id like `119-HR-10981`) and collection `meta` (doc `status`).
2. **Two scheduled cloud routines.** One runs Monday 12pm Eastern and one runs Tuesday 10am Eastern. Each follows `CLOUD_CHECK.md` from this repository, which screens new bills and writes them to the team page's database.
3. **This public GitHub repository,** https://github.com/thencuscr/us-china-bill-tracker. The routines download the program from here on every run. It also holds the Congress.gov API key, in `config.json`.

The old owner's page and routines belong to the old owner's account and will stop when that account closes. Your job is to create the new owner's own copies and carry over the existing data.

## Step 0: Get what you need
Ask the user for the old team page link if they haven't given it. The default is https://claude.ai/artifact/9SkspfwwQaT8ZzUfLGVZmS. Call it OLD_PAGE.

Get the files:
git clone --depth 1 https://github.com/thencuscr/us-china-bill-tracker /tmp/bw

If you can't run commands, for example in a chat without a computer, tell the user to start a session at claude.ai/code instead and stop.

## Step 1: Check the cloud network setting
The routines need api.congress.gov and www.congress.gov. Run:
curl -s -o /dev/null -w '%{http_code}\n' https://api.congress.gov/
curl -s -o /dev/null -w '%{http_code}\n' https://www.congress.gov/

If either prints 000, or a proxy reports 403 "no rule or network setting allows this host", the user's cloud environment is blocking it. Stop and walk them through Part 1 of HANDOFF.md: add both addresses to their environment's network access, or choose Full access. Then start a new session, because network settings apply to new sessions only.

If you're running on the user's own computer rather than in the cloud, this check doesn't tell you about the cloud environment. Continue, but remind the user that Part 1 of HANDOFF.md still has to be done.

## Step 2: Publish the new team page
Publish /tmp/bw/team_page.html as a new claude.ai artifact on the user's account, using the Artifact tool:
- Title: "U.S.-China Bill Watch". Icon: "document".
- Capabilities: the page uses the shared database, the viewer's profile (to show who approved each bill), and file downloads (for the spreadsheet). Load the artifact-capabilities skill first and declare exactly those three: `db`, `user` with the profile scope, and `downloads`.
- Do not change the page's code.

Call the new link NEW_PAGE. Tell the user the new link.

## Step 3: Copy the existing data from the old page
1. Use ArtifactData "query" on OLD_PAGE, collection "bills", with no `where`, limit 1000, and out_dir "/tmp/bw/migrate". If the result has a next_cursor, query again with that cursor until there are no more pages.
2. ArtifactData "get" OLD_PAGE, collection "meta", doc_id "status". Save its data to /tmp/bw/migrate/status.json.
3. Write every saved bill into NEW_PAGE: ArtifactData "batch", up to 50 writes per batch, each `{"op": "set", "collection": "bills", "doc_id": "<file name without .json>", "file_path": "<that file>"}`. These are new documents, so send no if_version. Then "set" NEW_PAGE collection "meta", doc_id "status", with file_path /tmp/bw/migrate/status.json.
4. Skip any other collections and documents, such as meta/cloud_test.
5. Check that the number of bills in NEW_PAGE matches the old page, and tell the user the count.

If the old page can't be read (not found, or no access): the old owner hasn't shared it with this user, or their account has already closed. Tell the user. If the old owner is still around, they can share it from the page's Share menu, and you can try again. Otherwise, continue with an empty page. The next check will fill it from that week onward, but earlier approvals won't carry over.

Note for the user: the old page records who approved each bill as account ids that only mean something on that page. On the new page, old decisions will show "Approved by a teammate". New decisions show real names.

## Step 4: Create the scheduled routines
Use whatever routine tool you have: RemoteTrigger, the remote-control `create_trigger` tool, or the /schedule skill. Routines run in the user's default cloud environment. If you need an environment id, list the environments and use the user's default.

The prompt for both routines is the contents of /tmp/bw/CLOUD_CHECK.md:
- Remove the `<!-- ... -->` comment at the top.
- Replace TEAM_PAGE_URL with NEW_PAGE.

Create these routines:

| Name | Schedule (cron, UTC) | Enabled |
| --- | --- | --- |
| U.S.-China Bill Watch (Monday 12pm ET) | `0 16,17 * * 1` | yes |
| U.S.-China Bill Watch (Tuesday 10am ET) | `0 14,15 * * 2` | yes |
| Bill Watch manual run | none; a one-time run far in the future is fine | **no** |

Settings for all three:
- Model: claude-sonnet-5-5, or the account's best available Sonnet.
- No git repository source. The prompt clones the public repository itself.
- Allowed tools: Bash, Read, Write, Edit, Glob, Grep, ToolSearch, ArtifactData.
- No connectors: send `clear_mcp_connections: true` if your tool supports it.

For the manual run, add this line at the very top of the prompt: `MANUAL RUN: skip Step 0 entirely (do not check the time) and start at Step 1. Otherwise follow every step exactly.`

Why two hours each: Eastern time is UTC−5 in winter and UTC−4 in summer. The prompt's Step 0 makes the run that lands on the wrong hour stop immediately. So the routine page will show one short "skipped" run each Monday and Tuesday, and that's expected.

## Step 5: Test it
Run "Bill Watch manual run" now. It takes about 10 to 25 minutes, mostly waiting on Congress.gov. When it finishes, read its report. If there's an error, find it in the Problems table in HANDOFF.md and help the user fix it. A run that finds 0 new bills is fine: it means the old owner's checks already posted this week's bills, or Congress is out.

## Step 6: Wrap up
Tell the user, in plain words:
- The new page link (NEW_PAGE). Remind them to share it with the team from the page's Share menu, with access that lets people use the page, not just view it.
- The routines and when they run. Link to claude.ai/code/routines.
- That the old owner should pause their own two routines, "U.S.-China Bill Watch (Monday 12pm ET)" and "(Tuesday 10am ET)", at claude.ai/code/routines. Until then both sets will run, and the old page will keep getting updates nobody needs.
- That README.md in the GitHub repository still lists the old page link, so someone with GitHub access can update it. It doesn't affect anything.
