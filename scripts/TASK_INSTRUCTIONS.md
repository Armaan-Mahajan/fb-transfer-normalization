# Scheduled task instructions

Paste the block below into the **Instructions** field of a Cowork scheduled task.

Settings: folder **Transfer Normalization**, frequency **Custom / 18:00 on 5 Feb and
5 Sep**, permissions **Automatically approve**, **Only on this computer** ON.

Two launchd jobs bracket it — `fetch_raw.sh` at 16:00 stages the data, and
`commit_and_push.sh` at 19:00 commits and pushes whatever the run produced. The run
itself never touches git or any credential.

---

Write the transfer-window report for the Transfer Normalization project. You have no
memory of previous runs; everything you need is below or in the repo.

The project is a hedonic price index for football transfer fees. The repo is in your
mounted folder at "Transfer Normalization/fb-transfer-normalization". Read its README.md
first — it explains the four models and every figure you may update.

Work directly in the mounted repo. Do NOT run any git command, do not clone anything, and
do not touch credentials — a separate job on this machine handles committing and pushing
an hour after you finish. Your job ends when the files are written.

Determine the window from today's date: a February run reports the preceding winter window
(5 Feb 2027 -> winter_2027.md, label "Winter 2027"); a September run reports the summer
window just closed (5 Sep 2026 -> summer_2026.md, label "Summer 2026").

STEP 1 — CHECK THE DATA IS FRESH
  cd into the repo and run ./scripts/check_data.sh 10
A launchd job downloads fresh data two hours before you run. If this exits non-zero the
download did not happen: STOP, write nothing, and report that the data is stale. Do not
try to download it yourself — the host is unreachable from your sandbox by design.

STEP 2 — RUN THE PIPELINE
  ./refresh.sh
All seven stages should complete. fetch_data.py falls back to cached files if the network
refuses, which is expected and fine. If a later stage fails, STOP and report which.

STEP 3 — WRITE THE REPORT
Read latest_findings/initial_findings.md for the required structure, tone and baseline
figures, plus the most recent previous report if one exists. Write
latest_findings/<summer|winter>_<year>.md in the same section order.

Tone is neutral and machine-authored: no first person, no personal voice. Lead with what
CHANGED since the previous entry, using its "What the next entry should report" list as
your agenda. Every figure must come from the regenerated pipeline outputs — never carry a
number forward by hand and never invent one. Say plainly when something did not move.

STEP 4 — UPDATE README AND SITE WHERE WARRANTED
You may (a) replace any figure in README.md or site/index.html that the pipeline now
contradicts, and (b) add a sentence or table row for a genuinely new finding — a new
entrant to the era-adjusted top ten, a coefficient that changed sign or significance, a
new index high. Do not restructure prose, change the project's voice, or remove existing
caveats. README.md is in Armaan's first-person voice; match it. site/index.html copy is
explanatory; match that. If a change needs judgement you cannot make confidently, leave it
and flag it in the report instead.

STEP 5 — DROP THE SENTINEL, LAST
Only once everything above succeeded, write the window label as the sole line of
.automation-complete in the repo root:
  echo "Summer 2026" > .automation-complete
It must read exactly "Summer YYYY" or "Winter YYYY" — the publish job validates it and
refuses anything else. If any earlier step failed, do NOT write this file. Its absence is
how the pipeline knows not to publish.

STEP 6 — REPORT BACK
A few sentences: the window, whether the index moved and by how much, the most notable
finding, which files you changed, and anything you left for Armaan. If a step failed, say
which and stop — never work around a failure.
