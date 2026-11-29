# Git workflow guide (you run every command yourself)

Never fake history: the marking checks real commits, PRs, reviews and a real conflict.

## 0. First push
```bash
cd CSE3206-Lab6-Project
git init -b main
git remote add origin https://github.com/sohan4026/CSE3206-Lab6-Project.git
git add .
git commit -m "chore: add initial project skeleton and documentation"
git push -u origin main
```
(If the repo already has a README, run `git pull origin main --allow-unrelated-histories` first.)

## 1. Branch naming convention
`feature/<name>`, `fix/<name>`, `docs/<name>`, `test/<name>`  (lowercase, hyphens).

## 2. Normal feature branch, ACCEPTED pull request
```bash
git checkout -b feature/csv-export-header
# make a small change, e.g. edit the CSV header text in participant_service.py
python -m unittest discover -s tests/unit -t .      # make sure tests still pass
git add -A
git commit -m "feat(participants): add 'Checked in' column label to CSV export"
git push -u origin feature/csv-export-header
```
On GitHub: **Compare & pull request** -> write a description -> create.
Wait for the green CI check -> **Merge pull request** (squash or merge commit).
Back locally: `git checkout main && git pull`.

## 3. REJECTED / REVISED pull request (needs a second person or your second account)
```bash
git checkout -b feature/event-reminder-banner
# make a change that has a real problem, e.g. add a feature with no test
git add -A && git commit -m "feat(events): add reminder banner on event page"
git push -u origin feature/event-reminder-banner
```
Open a PR. A reviewer (friend/classmate added as collaborator) chooses **Review changes -> Request changes**
and writes a real comment, e.g. "please add a unit test". Then you fix it:
```bash
git add -A
git commit -m "test(events): add unit test for reminder banner as requested in review"
git push                       # the PR updates automatically
```
The reviewer approves, then you merge. Keep the screenshot of "Changes requested" and of the later approval.
(If you have nobody to review, close one PR with the comment explaining why, which counts as a rejected PR.)

## 4. A real merge conflict
Two branches change the SAME line of the SAME file:
```bash
git checkout main && git pull
git checkout -b feature/email-subject-a
# edit app/patterns/notification_factory.py: change the subject "Campus Events update" to "CEMS notification"
git commit -am "feat(notifications): rename email subject to CEMS notification"
git push -u origin feature/email-subject-a

git checkout main
git checkout -b feature/email-subject-b
# edit the SAME line: change the subject to "Campus Events alert"
git commit -am "feat(notifications): rename email subject to Campus Events alert"
git push -u origin feature/email-subject-b
```
Merge A through a pull request first. Then update B:
```bash
git checkout feature/email-subject-b
git pull origin main           # CONFLICT in notification_factory.py
```
Open the file; you will see:
```
<<<<<<< HEAD
        ...your version (B)...
=======
        ...main's version (A)...
>>>>>>> origin/main
```
Choose/merge the final text, delete the three marker lines, then:
```bash
python -m unittest discover -s tests/unit -t .
git add app/patterns/notification_factory.py
git commit -m "merge: resolve email subject conflict between branches a and b"
git push
```
Note in your report: which file, which lines, and why you kept the final wording.
NOTE: if you change the subject, update the expected text in `tests/unit/test_notification_patterns.py` too.

## 5. Useful history commands
```bash
git log --oneline --graph --decorate --all     # screenshot this for your report
git status
git branch -a
git diff
```
Commit message style: `type(scope): short summary`  (feat, fix, test, docs, chore, refactor, ci).
