# CLAUDE.md: agreements and context for this project

This file is for any Claude (Code) session working on this repository. Read it fully
before doing anything.

**Also read `ReferenceDocuments/DATA_NOTES.md` if it exists.** It holds notes about the
real volunteer data and is kept out of git for privacy.
**And read `LOCAL_CLAUDE.md` if it exists** (not in git, `LOCAL*` in .gitignore): notes
about that particular clone/computer, e.g. a second machine without ReferenceDocuments.

The long history of how versions 1.0 and 1.1 were built (every step, test and
measurement) was removed on 2026-12-22; it is in git (e.g. CLAUDE.md at tag `V1.1`).

## What this is

A tool to automate the volunteer schedule of **PonyCon Holland**, a 3-day convention
(Friday afternoon to Sunday evening) with about 40 volunteers and 20-30 posts.
Making the schedule by hand takes the volunteer manager about 3 days.

The volunteer manager is good with Python and wants to **follow along and understand
the code**. Explain, keep code plain and well commented, no clever tricks.
The user is also using this project to get reacquainted with Python and TDD, and
likes to write tests (and often code) themselves; Claude reviews and explains.

## How we work (agreed, please follow)

1. **Say what you will do before doing it, and wait for an OK.** Take it slow,
   one small step at a time.
   *Exception:* `CLAUDE.md` and `ReferenceDocuments/DATA_NOTES.md` may be updated
   without asking. Keep them current when agreements, decisions or status change.
   Anything privacy-sensitive (about specific people) goes in DATA_NOTES.md, never here.
   **Keep the README Status in sync** with the roadmap below (a short version, without
   implementation details) whenever a roadmap item is done or the roadmap changes.
   **Code in `scheduler/` and `tests/`: only suggest it, the user types it in.** Then
   review their file when asked. (Often the user asks Claude to write tests and/or code
   once they approved the list; then Claude does, and checks them, see "Checking tests".)
2. **Test-driven development.** For every step:
   tests first and let the user read them, run them and see them fail (red),
   then just enough code to pass (green), tidy up, the user commits.
3. **Every test uses `# Arrange`, `# Act`, `# Assert` comments**, even when a section
   is empty (write a short comment saying why). Keep Act and Assert on separate lines
   (`result = f()` then `assert result == ...`). One behaviour per test, a name that
   reads like a sentence, a one-line docstring.
   **Tests that depend on settings pass them explicitly** (never rely on the defaults in
   model.py): e.g. `RULES = Settings(60, 180, 30)` at the top of
   test_solver_work_stretches.py, names say "the minimum/maximum" rather than a number.
   The defaults themselves are pinned by `test_default_settings_match_the_agreed_rules`
   in test_model.py. Use concrete numbers in test data; don't compute it from settings.
   **Expected results are built with loops over concrete ranges** (user, 2026-11-04),
   e.g. `for block in range(0, 4): expected[("Tickets", 1, block)] = "Mock Mane"`,
   not written out entry by entry. The user likes `[*range(0, 4), *range(8, 12)]` for
   several ranges of the same kind (with a short comment on what `*` does).
   **Workflow for new tests (agreed 2026-11-02):** Claude suggests tests, the user
   approves them, then Claude writes the test stubs in the test file: name, one-line
   docstring, empty `# Arrange` / `# Act` / `# Assert` sections, and
   `pytest.skip("not written yet")` as the last line, under `# Assert`. The user fills
   in each test and removes its skip line (then sees it go red). Code stubs in
   `scheduler/` raise `NotImplementedError`.
4. **The user handles version control** in VS Code / Sourcetree.
   Do not commit, push, branch or run other git commands that change state, unless the
   user specifically asks for that one action (confirmed 2026-11-05). Suggest a
   commit message when a step is done: **one line only** (user, 2026-11-24). **No branch
   name or topic in front** (user, 2026-11-25): a commit hook on both computers adds
   `[<last part of the branch name>] ` itself, so don't repeat it (e.g. no "Individual
   schedules: ..." on `feature/individual_schedules`); start with what changed. Read-only
   git commands (status, log, branch) are fine.
   **Branches (agreed 2026-11-01):** `main` = released versions (merge at milestones,
   tagged `V1.0`, `V1.1`, ...: capital V, lightweight tags). `develop` = everyday work;
   small one-session steps go straight on it. Bigger steps that take several sessions get
   a short-lived feature branch from `develop` (e.g. `feature/fixed-shifts`), merged back
   through a PR once done and green, then deleted. When starting a bigger step, remind
   the user to make the branch.
   **Branch protection on GitHub (set 2026-12-14, user):** `main` only through a PR (0
   approvals needed: the user approves their own), also for admins; `develop` allows direct
   pushes. Neither can be deleted or force-pushed.
   **Version numbers:** `SCHEDULER_VERSION` in `__main__.py`, major.minor ("1.1"); the user
   releases per minor version; a third number only for a hotfix on `main` between minors.
   The workbook format version is separate (see "Reading the workbook").
5. **Python only.** Python **3.14** in `.venv` (OR-Tools has no 3.15 wheels yet).
   Use the newer lowercase OR-Tools API (`new_int_var`, `add`, `solve`, `value`).
   **Type hints on every function we write** (agreed 2026-11-01): all parameters and the
   return type, e.g. `def solve(problem: Problem) -> Schedule:`.
   **Tests (revised by the user, 2026-11-18): every parameter of a test function gets a
   type hint too**, so Pylance can autocomplete fixtures: `monkeypatch:
   pytest.MonkeyPatch`, `capsys: pytest.CaptureFixture[str]`, `tmp_path: Path` (from
   pathlib), parametrize values their own type (`answer: str`, `block: int`). The same
   for helper functions inside tests (e.g. a `fake_penalty(model: cp_model.CpModel,
   problem: Problem, works: Works) -> list[cp_model.LinearExpr]`). A return type on
   `test_...` functions is not needed (they return nothing). Existing tests and older
   functions without hints get them when we touch them anyway.
   **Line length: soft limit of 100 characters** (not PEP 8's 79). The user has a
   ruler at 100 in their local `.vscode/settings.json` (not in git), which also sets
   `files.eol` to CRLF and trims trailing whitespace on save. Style check:
   `python -m pycodestyle --max-line-length=100 scheduler tests`.
6. Files use **Windows line endings (CRLF)**; keep them that way when editing. Enforced
   since 2026-11-19 by `.editorconfig` (CRLF on save, with the "EditorConfig for VS Code"
   extension) and `.gitattributes` (`* text=auto eol=crlf`: git stores LF, checks out
   CRLF; xlsx/ods/png binary). A Linux-based shell can show line-ending noise in
   `git status` (e.g. LICENSE) that is not a real change; use
   `git -c core.autocrlf=true status`. Careful: `sed -i` in Git Bash turns CRLF into LF;
   edit with Python using `newline=""` / explicit `\r\n` instead.
7. The `.venv` is a Windows venv: the user runs the tests in VS Code
   (`python -m pytest`), not from a Linux shell.
8. **Never run the scheduler on real data without the user's explicit permission each
   time** (user, 2026-11-05): real data means the PCH workbooks and any other real input,
   e.g. data from other conventions (UKPC). The user wants to stay in control of those
   runs. The test suite, the test workbook and `tests/data/large_input.xlsx` are fine.
   **After every real-data run** (PCH or UKPC), run with `--debug-time` and add the times
   per step to `ReferenceDocuments/RUN_TIMES.md` (not in git; user, 2026-11-12).
   `ReferenceDocuments/time_runs.py` does several runs and averages each step.
9. **Done signal (user, 2026-12-17):** when Claude finishes a longer task on its own (an
   autonomous run, a long job the user left Claude to do), play the tune (Die Forelle as a
   music box, like a Samsung washing machine) as the very last step, so the user hears
   that it is done: `python -m tools.play_done_tune --short` (first two lines) for a task
   under 5 minutes, `python -m tools.play_done_tune` (the whole first verse) for a longer
   one.

## Working on its own (only when the user asks for it)

The user sometimes lets Claude do a whole feature alone (first tried 2026-11-29 for the
UKPC-style tabs; later the run summary and the penalty per rule). Only when the user
says so, for that task and branch; the normal agreements apply again afterwards.
- The same TDD steps, all done by Claude, **a commit for each step** (stubs, tests red,
  code green, tidy-up); one-line messages without a prefix.
- **Not allowed:** push, merge, switch branches, delete commits; amend only when really
  needed.
- **Decision log:** every point where Claude would have asked the user is written down
  (the question, the options, Claude's recommendation) and Claude carries on with the
  recommendation. Logs and a short final report go in `autonomous_experiment/` (in
  .gitignore since 2026-11-30), e.g. `DECISIONS_<feature>.md`, `REPORT_<feature>.md`;
  nothing about real data in them.
- Real data only as far as the user allowed it for that task (still `--debug-time` and
  RUN_TIMES.md); notes about real data in `ReferenceDocuments/`.
- At the end: the done signal (point 9).

## Privacy (important)

The repo is on GitHub (`Stichting-Dutch-Pony-Events/pch-volunteer-scheduling`, GPL-3.0).
**It is public** (found 2026-12-14, user confirmed; it used to be private), so everything in
git is visible to anyone. The user asked to be warned whenever they are (or might be)
putting privacy-sensitive data into the repo: check `git status` / new files when
relevant, and speak up rather than assume it's fine.

**No real volunteer data in git**: no form answers (they contain e-mail
addresses and real names), no schedules with nicknames, no notes about specific people,
no results of real runs. `.gitignore` excludes `ReferenceDocuments/` and all `.ods`,
`.xlsx`, `.csv` (except `tests/data/**` and `templates/*.xlsx`). Tests use small
**made-up** examples only. Findings about real data (PCH, UKPC) go in
`ReferenceDocuments/DATA_NOTES.md` only.

Fictional nicknames for tests and examples (never use real nicknames):
**Mock Mane, Testy Hooves, Dummy Dash, Sample Sparkle, Placeholder Pip**, and **Star
Fixture** for a volunteer who is clearly the preferred one ("star volunteer"; added
2026-11-18). All are puns on test words, so they can't be mistaken for a real nickname.
Generated examples use "Volunteer 01", "Volunteer 02", ...

## Technology

- **OR-Tools CP-SAT** as solver: hard rules are constraints, soft rules are weighted
  penalties in the objective. **openpyxl** for reading/writing `.xlsx`; no pandas.
  **pytest** for tests. Runs from the command line; later maybe a program with a window.
- **Package layout (since 1.1, option B):** three subpackages that mirror the tests:
  `scheduler/reading/`, `scheduler/solving/`, `scheduler/writing/`; shared by all at the
  top: model.py, errors.py, debug.py, summary.py, `__main__.py`. Each subpackage's
  `__init__.py` has only a docstring with a map of its modules (no re-exports); imports
  always use the full path (`from scheduler.reading.workbook import read_problem`).
  **Errors are always imported from `scheduler.errors`.** Keep the maps in
  `scheduler/__init__.py` and the subpackages up to date when a module is added.
- **Underscores:** a function used only inside its own module starts with `_`; a
  function used by other modules, or tested directly, has none.
- **Naming:** `create_` means "adds something to something else" (create_variables,
  create_post_schedule_sheet); a function that only computes a result is named after it or
  starts with a verb (place_shift_boxes). Names say what is preferred
  ("preferred_max_stretch", not "long_stretches"). "event" is reserved for the Events tab;
  "Fixed" for the Fixed tab. Shared code for several test files is "test tools", not
  "helpers" (e.g. `sheet_individual_schedules_test_tools.py`).
- **Import lines (agreed 2026-11-13):** three groups separated by a blank line: standard
  library, third party (openpyxl, ortools, pytest), then `scheduler` (then `tests` test
  tools). Within a group, `import x` lines first, then `from x import ...` lines, each
  alphabetical by module path (so `scheduler.debug`, `scheduler.errors`, `scheduler.model`,
  `scheduler.reading...`, `scheduler.solving...`, `scheduler.writing...`). One line per
  module, never the same module twice; names in the order CONSTANTS, Classes, functions,
  each alphabetical; a long line wraps in parentheses aligned after the `(`. No aliases
  (`import ... as`) and no `import *`; the one exception is `import scheduler.__main__ as
  command_line` in test_main.py. Import names, not modules; the exception is a
  table-of-contents function that imports modules so the calls read as a list
  (`hard_rules.add_demand_rule(...)` in solve()). This is isort's default order
  (`order_by_type`, line length 100).
- **Table-of-contents functions:** `read_problem`, `solve`, `write_output` and `main` stay
  short lists of steps; the work is in one function per tab / rule / step. In a module,
  the functions appear in the order the table of contents uses them. Prefer plain loops
  over comprehensions (the user finds loops easier to read).
- **Solver layout:** `solve()` in solving/solver.py: check the problem, create variables,
  call the rules, run CP-SAT, read the schedule. Each hard rule is a function
  `add_<name>_rule(model, problem, works) -> None` in `solving/hard_rules.py` with a
  docstring stating the rule in plain words; each soft rule `add_<name>_penalty(model,
  problem, works) -> list[cp_model.LinearExpr]` in `solving/soft_rules.py`, returning its
  terms already times the weight. Adding a rule = one new function + one line in
  `solve()`; `tests/solving/test_solver_uses_every_rule.py` finds every `add_..._rule` /
  `add_..._penalty` and checks solve() calls it once. **No Rule base class for now.**
- **Helper variables (rule of thumb, agreed 2026-11-22):** a helper variable that goes into
  a **penalty** needs bounds on both sides, so it always has exactly the meant value (e.g.
  `changes` in round times: two `>=` and two `<=`). Minimising alone only makes it right at
  the optimum; a schedule found before the time limit or Ctrl+C would report a penalty
  that is too high. A helper that only appears in a **hard rule** may have one side, as
  long as a wrong value can only make that rule stricter, never looser (e.g. `moves`,
  `stops` in stay at post, `escape` in the minimum stretch, `break_here` in meal breaks);
  say so in a comment next to it.
- **solving/variables.py:** the type alias `Works`
  (`dict[tuple[str, str, int], cp_model.IntVar]`, the solver's yes/no variables keyed by
  (volunteer_name, post, block); a variable only exists where the volunteer is qualified
  and available and the post has demand), `create_variables`, and lookups made once per
  rule: `variables_by_volunteer_and_block`, `variables_of` (a volunteer's variables in a
  block range), `blocks_of_convention` (first to last block with demand; not to be
  confused with `all_blocks` in model.py = every block of every day).
  `runs_of_consecutive_blocks` in model.py is shared by many parts.
- **reading/ layout:** `workbook.py` has `read_problem` (file, tabs, one reader per tab,
  checks across tabs); one module per tab (settings, volunteers, teams, posts, skills,
  events, demand, wishes), each with its reader first and then the helpers only it uses;
  `cells.py` has the helpers several readers share (`cell_text`, `find_columns`,
  `find_post_columns` and the `parse_*` functions). A new tab (e.g. Fixed) gets its own
  module.
- **writing/ layout:** `output.py` has `write_output` (the table of contents), one module
  per output tab named `sheet_<tab>.py`, shared helpers in `colours.py` and `layout.py`.
  Test files are named after the module: `test_sheet_<tab>.py`, plus `_helpers`, `_layout`
  etc. for a part.
- **Output tab names (user, 2026-12-09):** "Summary" (the first tab), "Post schedule" (one
  column per post slot), "Individual schedules" (one column per volunteer),
  "Individual schedules (UKPC)" (one row per volunteer, UK PonyCon style) and one
  "Team <team>" tab per team (only with the UKPC style). Since version 1.2 the UKPC tabs
  only come with `--ukpc`, and then instead of "Individual schedules". Last, hidden:
  "Assignments" (every assignment as a row, for reading a schedule back in).

## Repository layout

```
ReferenceDocuments/   (not in git) real data: DATA_NOTES.md, RUN_TIMES.md, time_runs.py;
                      one folder per convention (PCH2026/, UKPC26/), each with old/
                      for input backups and older outputs (see DATA_NOTES.md)
autonomous_experiment/ (not in git) decision logs and reports of autonomous work
scheduler/            __main__.py (the command line, `python -m scheduler`), model.py (data
                      classes, time helpers), errors.py, debug.py (--debug-time and
                      debug_print), summary.py (summary_lines and the data behind the
                      Summary tab's tables)
scheduler/reading/    workbook.py (read_problem), settings.py, volunteers.py, teams.py,
                      posts.py, skills.py, events.py, demand.py, wishes.py (one reader per
                      tab), cells.py (shared helpers, incl. the parse_* functions)
scheduler/solving/    solver.py (solve, make_cp_sat_solver, run_cp_sat,
                      raise_if_no_schedule), checks.py (check_problem, forced_work,
                      find_warnings), variables.py, hard_rules.py, soft_rules.py
scheduler/writing/    output.py (write_output), sheet_summary.py, sheet_post_schedule.py,
                      sheet_individual_schedules.py, sheet_ukpc_individual_schedules.py
                      (incl. the team tabs), sheet_assignments.py (hidden), colours.py (PALETTE, MEAL_COLOUR,
                      post_colours, team_colours, fill), layout.py (column_width,
                      fit_column_width, add_day_lines)
tests/                mirrors scheduler/: model/, reading/, solving/ (checks/, hard_rules/,
                      soft_rules/, plus solver tests), writing/, command_line/,
                      test_debug.py, test_summary.py; data/test_input.xlsx (made-up
                      workbook), data/large_input.xlsx (generated). Every test folder has
                      an empty __init__.py.
tools/                generate_large_example.py: writes tests/data/large_input.xlsx, a
                      made-up workbook in the shape of the PCH 2026 draft (45 "Volunteer
                      01".., teams, 28 posts, events and wishes; fixed seed). Not real
                      data: free to run any time. `python -m tools.generate_large_example
                      [out.xlsx]`. play_done_tune.py: the done signal (point 9).
templates/            VolunteerInput_template.xlsx: empty input workbook (all tabs and
                      headers, Settings with example values, no volunteer data). In git.
requirements.txt      ortools>=9.15, openpyxl>=3.1, pytest>=8.0, pycodestyle>=2.15
```

## Domain: how scheduling was done by hand

- A spreadsheet with half-hour rows and one column per post "slot", a volunteer nickname
  in each cell, grey = post closed. Columns were reused for other tasks and colours had
  mixed meanings. The new way: **one column per post, a number = people needed,
  empty = closed.**
- A check sheet summed per volunteer per half hour: +1 per post, +0.9 for a
  REALLY-want event, +0.5 for a like-to-attend event (capped at 0.9). 1 = fine,
  1.5/1.9 = working during a wished event, 2 = double booked. The tool replaces this.
- Volunteers belong to teams: Ticketing, Tech, Gopher, Drivers, Infobooth, Security.
  Drivers and security are few, so some unfairness in their hours is accepted (user,
  2026-12-17).
- Who may do what used to be in the manager's head. Now a **Skills matrix**:
  empty = never, 1 = can, 2 = good at it / likes it, 3 = main role.
- Volunteers fill in a form (CSV export): nickname plus semicolon-separated events they
  "would like to attend" and "REALLY want to attend". Names in the form are messy, so
  the Volunteers tab has a "Form name contains" column to map them to nicknames. Each
  volunteer lead may ask this differently, so for now the Wishes tab is the interface
  (the CSV import waits). The user will limit the form to 3 REALLY / 5 like wishes.

## Rules for the schedule

Hard (never broken), in `hard_rules.py`:
- every post gets exactly the number of people needed at each time block (demand)
- only volunteers with a skill score for that post, only when they are available
- nobody in two places at once
- a **work stretch** (continuous work, also across posts) is at least
  `min_stretch_minutes` (60) and at most `max_stretch_minutes` (180).
  Exception: a stretch shorter than the minimum is allowed only if it is spent at one
  post and covers exactly one short piece of that post's demand: a run of consecutive
  blocks in which the post needs at least k people (for some k) that is shorter than the
  minimum. Example: Tickets needs 2 in blocks 0-1 and 1 in blocks 2-7, so the second
  person may work just blocks 0-1. The whole piece goes to one person.
- a break between two work stretches is at least `min_break_minutes` (30) (in
  practice usually ~2 hours: the user aims for roughly 50% work, 50% play)
- **stay at your post** during a work stretch: moving to another post only when the old
  post needs fewer people at that block, only as many as it needs fewer (people who stop
  then use up the drop too), and only for someone whose stretch would otherwise be shorter
  than the minimum (who already worked the minimum stops instead)
- maximum hours per convention day and in total (Settings defaults, per volunteer on
  Volunteers; empty = default, `none` = no limit). Defaults are `none` in the real
  workbooks: limits for everyone make CP-SAT much slower.
- a **meal break** in every meal window for every volunteer: at least the meal's break
  length of consecutive blocks without work (time not available counts as break)
- (version 1.2) fixed shifts placed by hand are kept

Soft (weighted penalties, in `soft_rules.py`; defaults in model.py, optional rows on
Settings), weights in points **per time block** unless said otherwise:
- skill score: 6 / 2 / 0 per block at a post with score 1 / 2 / 3
- start or end of a work stretch off the half hour (:15/:45): 10 each
- each work stretch: 20 (fewer, longer stretches)
- each block beyond the preferred maximum stretch (120 min): 6
- each block above the volunteer's fair share of the work: 20 (raised from 4 on
  2026-12-17 after tuning on PCH; below the share costs nothing). Fair share = the total
  demand shared in proportion to the lengths of the convention days a volunteer is
  there, capped at their hour limit (`fair_share_targets`).
- working during a wished event: 100 per block for REALLY-want, 20 for like-to-attend
  (the highest weight of the wishes covering a block, never the sum)

Possible later: hours far above the fair share costing more (a second tier); Question
vetting, Manestage clean and Sardine duty by the same person.

Time: **15-minute blocks**, numbered across the whole weekend (decided 2026-10-31,
option A): block = day number * 96 + (minutes since 06:00) / 15, Friday = day 0, so even
blocks fall on :00/:30. Times before 06:00 belong to the previous convention day:
"Saturday 01:00" means Saturday's night (on the calendar early Sunday) = block 172. The
workbook uses the same convention. Helpers in model.py: `block_of`, `day_and_time_of`,
`day_of`, `end_time_of` (a range to the very end of the convention ends at "06:00"),
`all_blocks`, `is_meal_time`, `meal_break_blocks`. **Daylight saving time is ignored.**

## Input workbook format

Tabs (all required, no others allowed): ReadMe, Settings, Volunteers, Teams, Posts,
Skills, Events, Demand, Wishes, Fixed. The workbook's own ReadMe tab explains each tab.
ReadMe is not read.
**Formatting (user, 2026-11-11):** header row coloured, everything below it white;
conditional formatting on Skills (green by score) and Demand (empty = grey = closed).
Header row: post columns on Skills and Demand vertical (90 degrees), the other headers of
Volunteers, Posts, Events, Wishes and Fixed at 45 degrees; Settings and ReadMe straight.
Posts include e.g. Tickets, Infobooth, Vendorguarding, Question vetting, Manestage clean,
Sardine duty, Event setup, Event assistance, Ticket check, Driving, Security (several),
GoH Security, Evening games, Cleanup and a few Friday-only posts.

**Reading the workbook (decisions still in force):**
- Input stays `.xlsx` (anything else = WorkbookError saying to save as .xlsx; a missing,
  damaged or locked file = a clear WorkbookError too).
- One public reader per tab, each reading only its own sheet and returning plain data;
  `read_problem` reads Settings first (the others need the days), then the rest, does
  every check that spans tabs and builds the `Problem`.
- Columns are found by header name (order free, extra columns ignored); a missing or
  duplicate required header = error. Completely empty rows are skipped; a row with data
  but no name is an error.
- **Errors:** `WorkbookError`, messages start with the tab and name row, volunteer, post
  or value ("Volunteers, row 7 (Mock Mane), Saturday: ..."). **Stop at the first error**
  (collecting all errors is a later item). ValueErrors from the `parse_*` functions are
  caught by the reader, which puts tab and row in front.
- **Settings:** by name in the Setting column. Only known names are allowed; required
  rows must be present and filled in; an **optional row that is missing or empty = the
  default** from `Settings()`. `Workbook format version` must equal
  `WORKBOOK_FORMAT_VERSION` (now **5**; raise it only when the workbook layout changes).
  Time step must be 15, Day boundary 06:00. Days: comma separated, any names, the first is
  day 0. Stretch and break minutes must be on the 15-minute grid (stretches at least 15,
  minimum <= maximum, preferred <= maximum when filled in). Hour limits: whole hours or
  `none`. Meal windows: optional rows "<day> breakfast/lunch/dinner" (day from the Days
  row), value a time range; break lengths per meal (0 = no break). Weights: whole numbers
  >= 0. The reader switches every soft rule on.
- **Availability** (Volunteers, one cell per day): `yes` = the whole convention day,
  one range like `08:00-18:00` = only then, `no` or empty = not that day; case and spaces
  ignored; anything else is an error (a typo must never silently mean "unavailable").
  End exclusive; ranges past midnight follow the day convention; end `06:00` = the end
  of the day. A volunteer available on no day = error. Several ranges in one cell: not
  supported (rare; fix by hand).
- Skills: 1/2/3, empty = never; a volunteer without any score = error. Demand: whole
  numbers, empty or 0 = closed; a row with Day and Time but no numbers is fine. Every
  post on Posts needs a column on Skills and Demand, and every name/post must match
  across tabs exactly.
- Colours (Posts, Teams): hex codes, `#` optional, stored in capitals; empty = no colour
  (the output then picks one from its palette). Teams: every team on Volunteers must be
  on Teams; an empty Team is fine.
- Events: Code (at least three characters, capital letters A-Z and digits, the first a
  letter; unique), Name in form, Room, Day, Start, End. Wishes: Nickname, Event code,
  Level ("Really" or "Like"); a duplicate (nickname, code) is an error.
- Note for openpyxl: a conditional-formatting fill needs `bgColor` as well as `fgColor`
  (`PatternFill(fill_type="solid", fgColor=x, bgColor=x)`), otherwise Excel shows no
  colour (LibreOffice does).

## Solving and the command line (decisions still in force)

- **Pre-checks before CP-SAT** (`check_problem` in checks.py): quick and exact (a reported
  problem is always real), each raising a child of `NoScheduleFound`:
  `FixedShiftImpossible` (first: not qualified, not available, post closed, more fixed
  than needed), `MealBreakDoesNotFit`, `NotEnoughQualified`, `NotEnoughVolunteers`,
  `ForcedWorkBreaksARule` (forced work = a fixed shift, or a post needs exactly as many
  people as are qualified and available; at two posts at once, too long, no meal break),
  `NotEnoughHours`, and last forced work above an hour limit (`ForcedWorkBreaksARule`
  again, after the hours checks: when only one volunteer can do a post, the hours check
  per post says it more clearly; agreed 2026-12-30). All problems at once, at most 10 lines plus
  "and N more"; consecutive blocks with the same problem become one time range. Plain
  `NoScheduleFound` = CP-SAT proved there is none. `TimeLimitReached` is separate (a
  schedule may still exist). Warnings (`find_warnings`) don't stop a run: printed, then
  the run carries on.
- **Soft rules can be switched off:** `Settings.soft_rules` (a frozenset of names from
  `SOFT_RULE_NAMES` in model.py; unknown name = ValueError in `__post_init__`); empty by
  default, so `Settings()` = hard rules only and each test switches on exactly its own
  rule. Each rule checks its switch as its first line and returns `[]` when off (every
  rule has an "off returns []" test).
- `solve()` keeps the penalty terms per rule; the `Schedule` reports `penalty`,
  `lowest_possible_penalty`, `proven_optimal`, `penalty_per_rule` and `progress` (one
  `SearchPoint` per schedule found). `add_fewer_stretches_penalty` also adds
  `sum(starts) >= minimum_work_stretches(problem)`: rules out no valid schedule but
  raises CP-SAT's lower bound (needs the demand to be met exactly, so tests with fixed
  work must have exactly that work as demand).
- **Callbacks:** `solve(problem, time_limit_seconds, on_first_schedule, on_stopping,
  on_better_schedule)`; solve() itself stays silent, the command line passes functions
  that print (a window program could pass its own).
- **Ctrl+C (Windows):** CP-SAT's own `catch_sigint_signal` kills the process on Windows,
  so it is off; `run_cp_sat` runs the search in a thread and installs its own SIGINT
  handler during the search (calls `stop_search`, `on_stopping` once), putting the old one
  back afterwards. Ctrl+C before a first schedule = KeyboardInterrupt, the command line
  says "Stopped by Ctrl+C. No schedule written." `signal.signal` only works in the main
  thread. A CP-SAT search with catch_sigint_signal on leaves its handler behind for the
  rest of the process (tests put back `signal.default_int_handler`).
- **Command line:** `python -m scheduler input.xlsx output.xlsx [--overwrite]
  [--time-limit MINUTES] [--verbose] [--ukpc] [--debug-time]`, plus `--version`. Cheap checks first
  (output .xlsx, not the input, folder exists, not locked by Excel); an existing output
  asks `Overwrite it? [y/N]`. Time limit in whole minutes (default 10), seconds from
  solve() inward. Progress lines on stdout with `[HH:MM:SS]` in front (`_say`); errors one
  line on stderr, no traceback; exit 0 = written, 1 = something went wrong, 2 = argparse
  usage error. After the run a summary (`summary_lines`). `--debug-time` prints a line at
  the start of every reader, rule and sheet, so the gaps show where the time goes.

## Output (decisions still in force)

- **Post schedule:** columns Day, Time, then one column per post slot ("Tickets 1",
  "Tickets 2"; a post that never needs more than one keeps its plain name), rows every
  15 minutes per day from half an hour before the first to half an hour after the last
  demand. `assign_slots`: someone who worked at the post in the block before keeps their
  slot, newcomers get the lowest free slot in name order; when the post needs fewer people,
  a stayer above the new number moves to the lowest free slot. Header bold and in the post
  colour; dark grey A6A6A6 where the post is closed, light grey D9D9D9 where it needs fewer
  people than the slot number; a medium line between days; meal times light orange in
  Day/Time.
- **Individual schedules:** one column per volunteer (alphabetical, team under the name
  in the team colour), rows every 30 minutes. Each shift (a run at one post) is a box in
  the post's colour with an outside border, post name in the top cell, times ("08:15-10:00")
  in the bottom cell; a one-row box has both in one cell, joined by a no-break space
  (a plain space piece in rich text is dropped by Excel). A box in a row already used is
  pushed one row down (and shortened if possible); start/end times that don't line up
  with the box's rows are bold. **No merged cells** (the user dislikes them). Shrink to
  fit, not wrap (wrapping makes Excel grow rows unevenly). Free cells white when available
  in convention hours, grey otherwise.
- **UKPC style:** one row per volunteer; a shift edge on a whole hour keeps the thick hour
  line.
- **Summary tab:** the summary lines, then tables with a chart each (hours worked, hours
  per team, fair share per volunteer, penalty per rule with the unavoidable part, the
  search progress).
- openpyxl speed: never call `sheet.max_row` inside a row loop (it scans every cell);
  share style objects instead of making one per cell.

## Checking tests (lessons learned)

- **Tests green by luck:** without an objective CP-SAT tends to pick the *last*
  volunteer in the list, so in preference tests put the preferred one **first**. After
  implementing a soft rule, run its tests in a scratch copy without the rule (or without
  the minimize line) for a few CP-SAT seeds: each preference test must go red.
- **Variant check:** after implementing, break each part of the code in a scratch copy
  (never with git checkout in the repo) and check that its own test goes red.
- For counting penalties, fix the work by hand and check `objective_value`, once with
  `minimize` and once with `maximize` (the worst case catches a missing upper bound).
- Seeing an output workbook: Excel via PowerShell COM works (no LibreOffice): open the
  output, `UsedRange.CopyPicture(1, 2)`, paste into a `ChartObjects().Add(...)` chart,
  `Chart.Export("x.png")`, then read the PNG. Charts on the Summary tab only export from
  a **visible** Excel, scrolled to each chart (invisible gives empty PNGs).

## Roadmap

**Where we left off (2026-12-31):** on `feature/assignments-tab`, all tests green (1229),
pycodestyle clean. Version 1.2 steps 1 (fixed shifts, PR #19), 2 (`--ukpc`) and 3 (the
hidden Assignments tab, tried on PCH and UKPC data) are done; the branch still needs its PR
into `develop` (the user pushes and merges). The PCH draft has a fixed shift at a closed
post (see DATA_NOTES.md), for the user to fix. Next: step 4, reading a schedule back in
from the Assignments tab. Still open: the small steps below (the duplicate fixed shift
warning, fixed shifts in the large example).

**Released:** version 1.0 (2026-11-12, PR #4, tag `V1.0`): a schedule for real data
following the main hard rules, from the command line. Version 1.1 (2026-12-17, PR #18,
merge commit `4e47df3`, tag `V1.1`): subpackages, soft rules, solver progress and Ctrl+C,
individual and UKPC-style schedules, post schedule cosmetics, meal breaks, forced work
pre-checks, event wishes, run summary and Summary tab, penalty per rule, `--version` and
`--verbose`. Release notes on GitHub.

### Version 1.2 (agreed with the user, 2026-12-22)

Theme: changing an existing schedule without redoing everything. Proposed order (each its
own branch from `develop`; to confirm per step):
1. **Fixed shifts** (Fixed tab): **done** (2026-12-30, PR #19 merged into `develop`). `FixedShift` and `Problem.fixed_shifts`, `reading/fixed.py`
   (`read_fixed`), Fixed a required tab (format version stays 5), cross-tab checks in
   read_problem, the hard rule `add_fixed_shifts_rule` (variables pinned to 1), the
   pre-check `FixedShiftImpossible` (not qualified, not available, post closed, more fixed
   than needed), and fixed blocks count as forced work (plus forced at two posts at once,
   and forced hours above a limit). Decisions (agreed with the user): a fixed shift outside
   the demand = error; the hard rules apply to fixed shifts; overlapping fixed shifts of
   one volunteer are a forced work problem, not a reading error; marking fixed shifts in
   the output comes later. First real-data catch (2026-12-31): the PCH draft's one fixed
   shift is at a closed post, and the pre-check says so.
2. **`--ukpc`:** **done** (2026-12-30, straight on `develop`): the UKPC-style tabs
   ("Individual schedules (UKPC)" and the "Team <team>" tabs) only with `--ukpc`, and then
   *instead of* the default "Individual schedules" tab (`write_output(..., ukpc=...)`).
3. **Assignments tab:** **done** (2026-12-31, `feature/assignments-tab`). Changed by the
   user from the first plan (one row per shift with Hours and Notes): a **hidden** tab for
   the program, not for people, the last tab: `schedule.assignments` as they are, one row
   per (volunteer, post, block): Nickname, Day, Time, Post, sorted by nickname, then block
   (day order, then time; night blocks under their convention day). Day and Time instead
   of the block number, so a row keeps its meaning when the Days change. Header bold,
   frozen; no colours or column widths. `writing/sheet_assignments.py`
   (`create_assignments_sheet`), in both styles (with and without `--ukpc`).
4. **Read a schedule back in** from an earlier output workbook: from the hidden
   Assignments tab (Day and Time back to a block with `block_of`), giving a `Schedule`.
5. **`check_schedule(problem, schedule)`:** every hard rule re-checked in plain Python (no
   CP-SAT), a list of violations. An independent second implementation that also catches
   bugs in the rules themselves, and checks schedules that did not come from solve()
   (hand edits, old hand-made schedules). Moved into 1.2 by the user, because step 6 needs
   to know where the earlier schedule no longer fits the changed input.
6. **Re-run from an earlier schedule (user, 2026-12-22).** Use case: the schedule is made,
   the day before the convention a volunteer falls ill; the lead changes the input (e.g.
   availability) and passes the last schedule as an argument (e.g.
   `--previous-schedule FILE`). The scheduler uses it as the starting point (CP-SAT hints,
   `model.add_hint`), although it is no longer valid, and a **soft rule penalises every
   change** against it (own weight in Settings), so it finds the best schedule with the
   fewest changes while still weighing the other rules. To decide: what counts as one
   change (per volunteer per block, or per shift moved/added/removed), the weight's
   default, what check_schedule's result is used for (a message before solving?).
7. **"Changes" tab (user, 2026-12-22):** every change from the earlier schedule, so
   volunteers quickly see whether their schedule changed (layout to decide, e.g. one row
   per volunteer with a change: before / after).

Small steps in between:
- Warnings (`find_warnings`): a post that is never open, a volunteer available for less
  than the minimum stretch, a meal break shorter than the minimum break, the same
  volunteer fixed twice at the same post with overlapping times (e.g. a row copied by
  accident; asked by the user).
- `tools/generate_large_example.py` also writes a handful of fixed shifts on the Fixed tab
  of large_input.xlsx (user, 2026-12-30): shifts that can be worked, so the large example
  still gives a schedule.
- `Settings.__post_init__` as a safety net for code that makes Settings directly (the
  reader already gives WorkbookErrors): minimum <= maximum stretch, minutes on the
  15-minute grid, days not empty and unique, hour limits >= 1, weights >= 0. The same for
  `Problem.__post_init__` (duplicate event codes, a wish for an unknown event).
- read_demand uses `parse_whole_number(post, text, 0)` (hint "a whole number, 0 = closed")
  instead of its own `int()` with `needed = -1`.
- Type hints on the parameters of the existing tests (mostly test_main.py, test_debug.py).
- The two round-times tests use `make_cp_sat_solver`.

### Later

- **Output:** a "No double check" tab (events, wishes, one column per volunteer grouped by
  team) for small changes by hand. A set time window for the Post schedule rows (optional
  Settings row e.g. `Schedule shows` = `08:00-02:00`, parsed like an availability range;
  user's choices: a minimum, demand outside it still gets rows; a day without demand left
  out; one window for every day). Event columns (the programme per room) next to Day/Time
  on Individual schedules. Light grey for shifts before the doors open. An optional
  Settings row "Default post colour". Later the UKPC style may replace "Individual
  schedules" and take that name. More summary ideas: work stretch lengths, hours per skill
  score, people working vs available per half hour. The horizontal charts have their value
  axis at the top (`y_axis.crosses = "max"` would move it).
- **Event wishes part 2:** read the form CSV (when the volunteers are asked); fairness for
  volunteers with many wishes (they work ~0.7 h below their share): a budget of wished
  blocks per volunteer, or fair spread that also costs below the share. Then also revisit
  the Events tab column "Name in 2026 sheet".
- **Fair spread second tier:** hours more than 1 h above the share cost extra, so extra
  hours spread evenly within a group that must work above its share (drivers, security).
- **Command line:** CP-SAT's own log behind a flag; `--check` (only read and check the
  workbook); `--open` (open the output when done); an automatic output name; `--seed`; a
  separate exit code for "no schedule possible" (e.g. 3); `--quiet`.
- **Input:** collect and show all input errors at once; switch rules on/off from the
  workbook (may need a Rule class then); time step and day boundary configurable (the
  constants `MINUTES_PER_BLOCK`, `BLOCKS_PER_DAY`, `DAY_STARTS_AT_HOUR` move into Settings;
  format version up); maybe read `.ods` (a second front-end with e.g. odfpy, or converting
  with LibreOffice); generalise per-day settings ("<day> <something>") once a second kind
  appears besides meals.
- **One-off event shifts** (posts that are really a single event make the tabs very wide):
  the user wants to discuss it with another volunteer lead first. Ideas: an "Event
  assistance" post with the event name as a note, posts with a group and a shared skill,
  or a separate tab for one-off tasks.
- **A small program with a window:** pick the input workbook, start a run, show errors
  (e.g. tkinter or Streamlit; a Stop button calls `stop_search`).
