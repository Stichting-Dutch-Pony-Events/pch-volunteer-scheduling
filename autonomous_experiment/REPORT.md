# Report: the Full overview tab (autonomous experiment, 2026-11-29/30)

## The task

A new output tab that looks like the "Full Overview" sheet of the UK PonyCon 2026 staff
schedule, using our own structure, colours and data, with the per-team tabs as a bonus.
Claude worked alone on branch `feature/UKPC_style_individual_schedules`, in the usual
TDD steps, committing each step and never pushing. Every point where it would normally
have asked is in `DECISIONS.md` (D1-D17).

## The result

- **`scheduler/writing/full_overview_sheet.py`**, called by `write_output` after the
  Individual schedules tab:
  - **"Full overview"**: one row per volunteer (A-Z, the team below the nickname, in the
    team's colour), one column per quarter hour, the days side by side with a black
    separator, a thicker line at every whole hour. Each shift is a run of cells in its
    post's colour with "post / detail / times" centred across it, **without merged
    cells** (`centerContinuous`). Free time is white, unavailable or "convention closed"
    time grey.
  - **"Team <team>"**: one tab per team, the same overview with only that team's
    volunteers and the same columns.
  - Posts and teams without a colour get colours from a palette taken from the UKPC sheet,
    per post group, so the tab is readable without filling in colours (UKPC has none).
- **Tests:** 3 new test files with 56 test cases, plus one in test_write_output.py (712
  green in total, was 655; pycodestyle clean).
  Every behaviour was checked with a mutation run (break one line, a test must go red):
  41 mutations, all caught in the end.
- **Real data:** PCH and UKPC were run 5 times in total with short time limits. Writing all
  tabs takes under 2 seconds. The input workbooks were not changed.
- **12 commits of work** (stubs, red tests, green code, three rounds), from "decision log,
  module stub and 34 test stubs" to "team tabs implemented and added to write_output",
  plus one for this report.

## How it went

1. **First looked, then built.** Claude rendered the UKPC sheet to a picture via Excel
   (PowerShell COM: copy a range as a picture, export a chart as a PNG). Two small
   rendered experiments settled the main choices before any code was written: no merging
   (`centerContinuous` looks the same) and the row height / font sizes.
2. **The first version** (stubs, 35 tests, implementation) passed all tests on the first
   run and rendered well on the test workbook and on PCH.
3. **UKPC showed what the tests could not:** no colours at all in that workbook (every
   shift a white box) and long "post - detail" names that did not fit. A second TDD round
   added the palette colours (D13), the detail line and taller rows (D14).
4. **The team tabs** were a small third round: the overview was already written by one
   helper that takes a list of volunteers.

## Problems along the way

- **Tests and a CP-SAT run don't share the CPU well.** Running the test suite during a
  UKPC run left CP-SAT without a schedule after 3 minutes, and the tests took over 2
  minutes instead of 15 seconds.
- **Scripted edits.** Bash heredocs with `\n` inside Python code broke twice, and
  Git Bash's `sed -i` once turned a file into LF line endings (the known pitfall).
  Both were caught by running the tests and `file` before every commit.
- **A test with wrong reasoning.** The team order test assumed "Ticketing" comes before
  "Tech" in the alphabet; the mutation check showed the test could not fail, and it was
  fixed.
- **Command line tests that listed every tab** broke with each new tab; they now only
  check what they are about (D17).
- **A real UKPC post name ended up in git** (in D14 and one test), found by a final check
  for UKPC names before the last commit. Not personal data, but against the agreement to
  keep real data out: replaced by a made-up name in the last commit. The earlier commits
  of this branch still contain it (commits may not be deleted in this experiment); the
  user can decide whether that matters before the branch is pushed.

## Key decisions (details in DECISIONS.md)

- No merged cells: text centred across the shift instead (D2).
- One frozen name column instead of the names repeated before each day (D3).
- Days widened to whole hours; hours shown by a line, not spacer columns (D4, D6).
- Shift text "post / detail / times" in our time format; smaller font for short shifts;
  rows 45 points high (D7, D14).
- A palette for posts and teams without a colour, only on this tab (D13).
- Team tabs = the overview filtered per team, not UKPC's post view (D15, D16).

Borrowed from UKPC (to swap out later if wanted): the black separators and day band,
the dark red hour lines, the light orange whole hours, "(team)" under the name, the
team colour in the name column, the palette.

## Recommendations

1. **Look at the tab with the user's own eyes.** Claude judged the look from PNG renders
   only; whether it works on paper or on a phone was not tested.
2. **Choose the tabs on the command line** (the user's plan): the output of a big
   convention now has 3 + one per team tabs (UKPC: 12).
3. **Align the colour rules** of the Individual schedules tab with D13 (palette, or the
   planned "Default post colour" setting), so both tabs show the same colours.
4. **Warn about post colours close to the grey of "not available"** (or pick another
   grey): one PCH post group has such a colour.
5. **A UKPC-like post view per team** (D15 option b) would be the more useful team view
   for team leads; it fits together with the planned printable Schedule tab.
6. **For future autonomous work:** keep the render script (`Range.CopyPicture` + chart
   export) as a tool; it was the most valuable check of the whole experiment.
