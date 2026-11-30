# U.S.-China Bill Watch: Handoff Guide

This guide is for the person taking over the U.S.-China Bill Watch. **You don't need any coding or GitHub experience.** You'll click through a few settings pages and paste one message into Claude, and Claude does the technical work for you.

Set aside about **45 minutes**. Most of that is waiting while Claude works.

---

## Contents

1. [What the Bill Watch is](#1-what-the-bill-watch-is)
2. [How it works](#2-how-it-works)
3. [Checklist for the person leaving](#3-checklist-for-the-person-leaving)
4. [What you need before you start](#4-what-you-need-before-you-start)
5. [Part 1: Allow Congress.gov in your Claude settings](#part-1-allow-congressgov-in-your-claude-settings)
6. [Part 2: Ask Claude to set everything up](#part-2-ask-claude-to-set-everything-up)
7. [Part 3: Check that it worked](#part-3-check-that-it-worked)
8. [Part 4: Share the new page with your team](#part-4-share-the-new-page-with-your-team)
9. [Part 5: Switch off the old version](#part-5-switch-off-the-old-version)
10. [Using the Bill Watch each week](#using-the-bill-watch-each-week)
11. [Making changes](#making-changes)
12. [FAQ](#faq)
13. [Problems and what to do](#problems-and-what-to-do)
14. [Reference: links and files](#reference-links-and-files)

---

## 1. What the Bill Watch is

Every week, Congress introduces hundreds of bills. The Bill Watch automatically finds the ones that matter for U.S.-China relations and puts them on a shared web page. Your team reviews them there.

- It checks twice a week: **Monday at 12:00pm Eastern** and **Tuesday at 10:00am Eastern**.
- It looks at every bill introduced from **Tuesday through Monday** of that week.
- It casts a **wide net**. Most relevant bills never mention China, so it flags bills on topics like trade, export controls, AI, chips, critical minerals, fentanyl, Taiwan, and "foreign adversaries".
- On the team page, your team **approves** or **denies** each flagged bill. Approved bills can be downloaded as a spreadsheet with the bill number, title, sponsor (with party and state), date introduced, and a one-sentence summary.

No one's computer needs to be on. Everything runs in Claude's cloud.

---

## 2. How it works

There are three pieces. You'll only ever touch the first one day to day.

| Piece | What it is | Where it lives |
| --- | --- | --- |
| **The team page** | The web page where your team reviews bills. | A page on claude.ai, called an "artifact". |
| **The scheduled checks** | Two automatic jobs that run Monday and Tuesday. Each one finds the week's bills, has Claude read them, and posts them to the team page. | Your Claude account, at claude.ai/code/routines. They're called "routines". |
| **The program** | The instructions and code the checks use. | This GitHub page: https://github.com/thencuscr/us-china-bill-tracker. GitHub is just a website that stores files. You don't need an account to use it. |

**Why you need to set it up again:** the team page and the scheduled checks belong to whoever created them. When that person's Claude account closes, their copies stop working. This guide gives you your own copies, and it carries over all the existing bills and approvals.

---

## 3. Checklist for the person leaving

*If you're the person handing this off, do these before your last day. If you're taking over, make sure they're done.*

- [ ] **Share the current team page with your successor.** Open the team page, click **Share**, add their name, and give access that lets them use the page, not just view it. Without this, the existing bills and approvals can't be copied over.
- [ ] **Stay available until Part 3 is done**, in case there are questions.
- [ ] **After your successor finishes Part 3, pause your own two routines** (see [Part 5](#part-5-switch-off-the-old-version)).
- [ ] *(Optional)* **Give your successor access to the GitHub account `thencuscr`**, so they can change files later. The checks work without this.
- [ ] *(Optional)* **Ask your company's Claude admin** whether your artifacts and routines can be transferred to your successor's account. If they can, your successor can skip Parts 2 and 4, and the page keeps its link.

---

## 4. What you need before you start

- **A company Claude account** at claude.ai that includes **Claude Code**. In claude.ai, look for **Code** in the left sidebar. If you don't see it, ask your Claude admin.
- **Access to the current team page.** The person leaving shares it with you (see the checklist above).
- **About 45 minutes.**

You do **not** need a GitHub account, a Congress.gov account, or anything installed on your computer.

---

## Part 1: Allow Congress.gov in your Claude settings

Claude's cloud only visits websites it's allowed to. The Bill Watch needs Congress.gov, so you'll add it once.

1. Go to **claude.ai/code** in your web browser.
2. Below the message box, click the button showing a small cloud and the word **Default**. Then click **Choose environment**.
3. Find the environment called **Default** and open its settings. Look for a **gear** or **pencil** icon next to it.
4. Find the section called **Network access**.
5. Do **one** of these:
   - If you see a list of allowed websites, add these two lines **exactly** as written, then click **Save**:
     ```
     api.congress.gov
     www.congress.gov
     ```
   - If you can only choose a level, choose **Full** (sometimes called "All"), then click **Save**.
6. If you can't find these settings, or they're greyed out, your company's Claude admin controls them. Send them this message:

   > Please allow these two websites in my Claude Code cloud environment's network access: api.congress.gov and www.congress.gov. They're needed for our U.S.-China Bill Watch.

✅ **Done when:** both Congress.gov addresses are saved, or Full access is on.

> **Tip:** the screens may look slightly different from this description. If you get stuck, take a screenshot, paste it into any Claude chat, and ask "Where do I add allowed websites in this screen?"

---

## Part 2: Ask Claude to set everything up

1. Go to **claude.ai/code** and click **+ New** at the top left to start a fresh session. Starting a new session matters, because the network setting from Part 1 only applies to new ones.
2. Make sure the button under the message box still says **Default**. You don't need to pick a repository.
3. Copy the whole message below, paste it into the message box, and press **Enter**:

   ```
   Please set up the U.S.-China Bill Watch for me so that I own it. Follow the instructions at:
   https://raw.githubusercontent.com/thencuscr/us-china-bill-tracker/main/SETUP_FOR_CLAUDE.md

   The old team page is https://claude.ai/artifact/9SkspfwwQaT8ZzUfLGVZmS

   I'm not technical, so please explain each step in plain words and tell me if you need me to do anything.
   ```

4. Claude now works through the setup. It takes **20 to 40 minutes** in total, including a test run. While it works:
   - **If Claude asks for permission** to publish a page, write to the page's database, or create scheduled tasks, click **Allow** or **Yes**. Those are exactly the steps it needs.
   - **If Claude says Congress.gov is blocked,** go back to Part 1, then start a new session and paste the message again.
   - **If Claude says it can't read the old page,** the old page hasn't been shared with you yet. Ask the person leaving to share it (see the checklist), then tell Claude "It's shared now, please try again."
   - You can leave the tab open and come back later.
5. At the end, Claude gives you:
   - **Your new team page link.** Save it somewhere safe, for example as a bookmark.
   - The names of your **three new routines**.
   - The result of a **test run**.

✅ **Done when:** Claude says setup is finished and gives you your new page link.

---

## Part 3: Check that it worked

1. **Open your new team page link.**
2. Check that it shows the four tabs: **To review**, **Approved**, **Denied**, and **All bills**.
3. Click **Approved**. You should see the same approved bills as on the old page, grouped by week.
4. Click **All bills** and use the **Week** menu. Recent weeks should be there.
5. Under the title, look for **"Last checked …"** with today's date. That shows the test run worked.
6. Go to **claude.ai/code/routines**. You should see:
   - **U.S.-China Bill Watch (Monday 12pm ET)**, turned on
   - **U.S.-China Bill Watch (Tuesday 10am ET)**, turned on
   - **Bill Watch manual run**, turned off. That's expected: it's only for running a check by hand.

✅ **Done when:** all of the above look right. If something doesn't, see [Problems and what to do](#problems-and-what-to-do).

> On the new page, bills approved before the handoff show **"Approved by a teammate"** instead of a name. That's expected, because names can't be carried over between pages. New approvals show real names.

---

## Part 4: Share the new page with your team

1. Open your new team page.
2. Click **Share** (usually at the top right).
3. Add each teammate who reviews bills.
4. Choose access that lets them **use** the page. If they can only **view** it, their Approve and Deny clicks won't save.
5. Send your team the new link and ask them to **bookmark it and stop using the old one.**

✅ **Done when:** a teammate opens the new link and can see the bills.

---

## Part 5: Switch off the old version

Once your new version works, the person leaving should do this. Until they do, both versions run, which is harmless but wasteful.

1. Go to **claude.ai/code/routines**, signed in as the person leaving.
2. Open **U.S.-China Bill Watch (Monday 12pm ET)** and turn it **off** (pause or disable it).
3. Do the same for **U.S.-China Bill Watch (Tuesday 10am ET)**.

✅ **Done when:** only your routines are turned on. 🎉 **The handoff is complete.**

---

## Using the Bill Watch each week

**You don't need to do anything to make it run.** Here's what a normal week looks like:

1. **Monday around 12pm Eastern:** the check runs. New bills appear on the page within about 15 to 30 minutes.
2. **Tuesday around 10am Eastern:** a second check picks up bills that weren't in Congress.gov's system yet on Monday.
3. **Any time after that:** your team opens the page.
   - **To review** shows the bills Claude flagged. For each one, read it, edit the summary if you like, and click **Approve** or **Deny**.
   - **All bills** shows every bill introduced that week, flagged or not. Use it to approve a bill Claude missed.
   - **Approved** shows approved bills grouped by week. Use **Download all weeks (.xlsx)** for one spreadsheet with a sheet per week, or **Download this week** for a single week.
   - **Denied** keeps denied bills in case you change your mind. Every decision has an **Undo**.

**What's on each bill card:**
- **Relevance** (High, Medium, or Low) and a one-line reason for the flag.
- **Policy area and subjects:** official tags from Congress.gov. New bills often show "Subjects not yet assigned". Congress.gov adds these weeks later, and the page updates on its own for approved bills.
- **Summary:** the bill's official one-line purpose, for example *"To encourage, enhance, and integrate Green Alert plans throughout the United States, and for other purposes."* If the text isn't published yet, it says **"Bill text not yet available."**, and a later check fills it in automatically.

**To check on a run:** go to **claude.ai/code/routines**, click a routine, and open its latest run to read Claude's report. The report covers how many bills it screened, which it flagged, and any errors.

**To run a check right now** (for example, after fixing a problem): at **claude.ai/code/routines**, open **Bill Watch manual run** and click **Run now**. It runs even though it's turned off.

---

## Making changes

The easiest way to change anything is to **ask Claude.** Start a new session at claude.ai/code, describe the change in plain words, and include your team page link. Some examples:

- *"Change my U.S.-China Bill Watch routines to run on Mondays at 3pm Eastern instead of noon."*
- *"In my Bill Watch routines, also flag bills about [topic]."*
- *"Add a 'Policy Area' column to the spreadsheet download on my team page: [your page link]."*

**Changing the program files on GitHub** is only needed for deeper changes, and Claude will tell you if it is. To edit or upload files you need access to the `thencuscr` GitHub account. Ask whoever manages it. Once you have access:
- **To replace a file:** open https://github.com/thencuscr/us-china-bill-tracker, click **Add file → Upload files**, drag the file in, and click **Commit changes**. A file with the same name replaces the old one.
- **To edit a file:** click the file's name, click the **pencil** icon, make your change, and click **Commit changes**.

---

## FAQ

**Do I need to know how to code?**
No. Claude does the technical work. You click through settings and paste messages.

**Does my computer need to be on?**
No. The checks run in Claude's cloud whether your computer is on, off, or asleep.

**What does it cost?**
Each check uses some of your company's Claude plan, about 15 to 30 minutes of Claude working. There are no other costs. The Congress.gov key is free.

**Why does the routine page show two runs every Monday, one of them "skipped"?**
That's on purpose. Cloud schedules run on universal time (UTC), which doesn't change for daylight saving. Each check is scheduled at both possible hours. The one that lands on 12pm Eastern (or 10am on Tuesday) does the work, and the other stops within seconds. This keeps the timing right all year.

**Why are only some bills flagged?**
Claude flags bills a U.S.-China expert would plausibly want to know about, and leaves out things like post office namings and purely domestic programs. When unsure, it flags with Low relevance. Every bill is still on the **All bills** tab, so you can approve anything it missed.

**Claude missed a bill. Can I add it?**
Yes. Go to **All bills**, pick the week, find the bill, and click **Approve**. If Claude keeps missing a type of bill, ask Claude to adjust the routines (see [Making changes](#making-changes)).

**The summary says "Bill text not yet available." Will it update?**
Yes. Congress.gov often publishes bill text days or weeks after introduction. Each check looks for newly published text and fills in the summary automatically. You can also type a summary yourself before approving.

**What does "Subjects not yet assigned by Congress.gov" mean?**
Congress.gov's researchers add subject tags weeks or months after a bill is introduced. The checks refresh the tags on approved bills every week, so they fill in over time.

**Can several people review at the same time?**
Yes. Changes show up for everyone within a second or two. Each decision shows who made it. If two people click the same bill at once, the last click counts.

**What happens when Congress is in recess?**
The check finds few or no new bills, and the page shows the week with 0 bills. That's normal.

**Is the program on GitHub private?**
No, it's public, which is what lets the cloud checks download it without logins. It contains only the program and a free Congress.gov key, which reads public data. There's nothing confidential in it.

**What is the Congress.gov API key, and what if it stops working?**
It's a free password-like code that lets the program read Congress.gov's data. It's stored in `config.json` on GitHub. If it ever stops working, see "API key" in [Problems and what to do](#problems-and-what-to-do).

**Can I make a copy for another topic, like U.S.-India relations?**
Yes. Ask Claude to set up a second copy with different screening instructions and a new team page.

**What if I leave too?**
Hand it off the same way: share this guide with your successor and work through the [checklist](#3-checklist-for-the-person-leaving).

---

## Problems and what to do

**First step for almost any problem:** go to **claude.ai/code/routines**, open the routine, and read the latest run's report. Claude explains what went wrong there. You can also paste the report into a new Claude session and ask "How do I fix this?"

| What you see | What it means | What to do |
| --- | --- | --- |
| **"Last checked" didn't change after Monday or Tuesday.** | The check didn't run, or it failed partway through. | Open the routine at claude.ai/code/routines. Check it's **turned on**, then read the latest run's report and find the error in this table. When it's fixed, run **Bill Watch manual run** (Run now). |
| A run report mentions **"403 Forbidden"**, **"proxy"**, or **"no rule or network setting allows this host"**. | Claude's cloud is blocking a website. | Redo [Part 1](#part-1-allow-congressgov-in-your-claude-settings). Make sure both `api.congress.gov` and `www.congress.gov` are allowed. If the report names another website, add that too. Then use **Run now** on the manual run. |
| A run report mentions **"timed out"** or **"ReadTimeout"**. | Congress.gov was slow to respond. It happens occasionally. | Wait an hour, then use **Run now** on the manual run. The next scheduled check also catches up on its own, because nothing is lost. |
| A run report mentions **"API key"**, **"403"** from api.congress.gov, or **"OVER_RATE_LIMIT"**. | The Congress.gov key is invalid or used up. | Get a new free key at **https://api.congress.gov/sign-up/**. It's emailed to you within minutes. Then, with access to the GitHub account, open `config.json` on the GitHub page, click the **pencil** icon, replace the long code after `"congress_api_key":` (keep the quote marks), and click **Commit changes**. No GitHub access? Ask whoever manages `thencuscr`, or paste the new key into a Claude session and ask for help. |
| A run report mentions **"git clone"** failing, or **"repository not found"**. | The GitHub page was deleted, renamed, or made private. | Ask whoever manages the `thencuscr` GitHub account to restore it and make it public again. If it moved, ask Claude to update your routines with the new address. |
| The team page says **"Sign in to claude.ai to see the shared list."** | You're not signed in, or the page wasn't shared with you. | Sign in to claude.ai with your company account. If it still shows, ask the page owner to share it with you. |
| A teammate clicks **Approve** and it doesn't stick, or says it didn't save. | They have view-only access. | Open the page, click **Share**, and change their access to let them use the page. |
| The **Download** buttons are missing on the Approved tab. | The page was opened somewhere downloads aren't allowed. | Open the page directly at its claude.ai link in your browser. |
| **The old page stopped working** or says it doesn't exist. | The previous owner's account was closed. This is expected after the handoff. | Use your new page link. If you never finished Parts 1 to 4, do them now. Earlier approvals may not be recoverable, but the next check fills the page from that week onward. |
| **Bills appear twice**, or old bills reappear. | Unexpected. | Tell Claude in a new session: "Bills are duplicated on my Bill Watch page [link]. Please investigate." Include a bill number as an example. |
| **A routine is missing** from claude.ai/code/routines. | It was deleted, or it was created on another account. | Start a new session and ask: "Please recreate my U.S.-China Bill Watch routines following https://raw.githubusercontent.com/thencuscr/us-china-bill-tracker/main/SETUP_FOR_CLAUDE.md. Skip Steps 2 and 3. My team page is [your link]." |
| During setup, Claude **asks you to approve** something. | Claude asks before publishing pages, writing to the database, or creating routines. | Approve it if it matches what Claude said it was doing. If unsure, ask Claude "What does this do?" before approving. |
| You can't find **Code** or **routines** in claude.ai. | Claude Code isn't turned on for your account. | Ask your company's Claude admin to enable Claude Code for you. |
| **Something else.** | | Start a new session at claude.ai/code. Paste your team page link and a description of the problem (and a screenshot if you have one), then ask Claude to help. Mention that the setup is described in https://github.com/thencuscr/us-china-bill-tracker. |

---

## Reference: links and files

**Links**
- **Your team page:** the link Claude gave you in Part 2. *Write it here once you have it:* ______________________
- **Old team page (before the handoff):** https://claude.ai/artifact/9SkspfwwQaT8ZzUfLGVZmS
- **Your routines:** https://claude.ai/code/routines
- **The program on GitHub:** https://github.com/thencuscr/us-china-bill-tracker
- **Congress.gov API key sign-up:** https://api.congress.gov/sign-up/

**Files on GitHub** (you don't need to open these)

| File | What it's for |
| --- | --- |
| `HANDOFF.md` | This guide. |
| `SETUP_FOR_CLAUDE.md` | Step-by-step setup instructions written for Claude. |
| `CLOUD_CHECK.md` | The exact instructions each scheduled check follows, including what counts as relevant. |
| `bill_watch.py` | The program that gets bills, text, sponsors, and tags from Congress.gov. |
| `team_page.html` | The team page's design and behavior. |
| `config.json` | Settings, including the Congress.gov API key. |
| `README.md` | A short technical overview. |
| `export_seen.json` | A record of bills posted before the move to the cloud. |
| `check_against_newsletter.py`, `review.html`, `config.example.json`, `requirements.txt` | Supporting files. You can ignore them. |
