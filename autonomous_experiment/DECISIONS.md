# Decision log: the Full overview tab (autonomous experiment)

Every point where Claude would normally have asked the user or proposed a direction.
Format: the question, the options, the recommendation; Claude then went on as if the user
had chosen the recommendation. Nothing about real data in this file (that goes in
`ReferenceDocuments/DATA_NOTES_EXPERIMENT.md`, outside git).

"Borrowed from UKPC" marks a styling choice taken from the UKPC sheet because our own
structure had nothing for it (the user's answer 3): these are the ones to swap out later.

## Before the first test

### D1. How can Claude see the result?
- Options: (a) only check cell properties in tests; (b) render the sheet to an image.
- Recommendation: (b), via Excel over PowerShell COM (`Range.CopyPicture`, paste into a
  chart, `Chart.Export` to PNG), on top of the tests. Tried first on our existing tab.
- Why: "looks like" is visual; tests alone can't tell whether text fits.

### D2. Merged cells for a shift?
- Options: (a) merge the cells of a shift, like UKPC; (b) the text in the first cell with
  `horizontal="centerContinuous"` ("Center Across Selection") on every cell of the shift;
  (c) the text in the first cell, left aligned.
- Recommendation: (b). Rendered side by side with (a): it looks the same, and the user
  dislikes merged cells. (c) wraps the text inside one narrow cell and is unreadable.

### D3. One name column, or the names repeated before every day (as UKPC does)?
- Options: (a) repeat (UKPC: made for scrolling right on a phone in Google Sheets);
  (b) one name column, frozen.
- Recommendation: (b). Freezing keeps the names in view in Excel and LibreOffice, and it
  saves a column per day. Revisit if the sheet is meant for phones.

### D4. How to show the hours?
- Options: (a) spacer columns after every hour (UKPC has narrow ones); (b) a thicker line
  on the left of every whole-hour column.
- Recommendation: (b): no extra columns, so "one column = one quarter hour" stays true.
  Borrowed from UKPC: the dark red colour of the hour lines.

### D5. How to separate the days?
- Recommendation: one narrow black column between two days (borrowed from UKPC, which
  uses black separators). The day name is written above every whole hour in row 1, white
  bold italic on black (borrowed from UKPC), so you always see which day you scroll in.

### D6. Which quarter hours get a column?
- Options: (a) exactly the blocks from the first to the last demand of each day (like
  `rows_to_show`); (b) the same, widened to whole hours; (c) a fixed window.
- Recommendation: (b): every day starts on a whole hour and ends at the end of one, so the
  hour lines are always at the same place in each hour. Gaps in a day's demand keep their
  columns (like the other tabs). A day without demand gets no columns.

### D7. The text of a shift
- Recommendation: two lines, "Post" and "HH:MM-HH:MM", our own time format (leading
  zeros, no spaces), not UKPC's "9:00 - 9:15". No "detail" line: we have no such data.
  Row height 36 points; font 9, or font 7 for shifts of 3 blocks or fewer (rendered: this
  fits post names like "Security - Downstairs" in 30 minutes). A 15-minute shift with a
  long post name is still cut off; accepted, they are rare (minimum stretch 60 minutes).

### D8. Free cells
- Recommendation: like our Individual schedules tab, but per quarter hour: white when the
  volunteer is available then and some post has demand then, grey otherwise. UKPC greys
  out a whole row when someone is not there, which is the same idea.

### D9. A shift that runs across 06:00 (the day boundary)
- Options: (a) split it into one piece per day, each with the whole shift's times;
  (b) each piece with its own times.
- Recommendation: (a): the reader wants to know the real shift, the colours show which
  part is in which day. Rare in practice.

### D10. The name column
- Recommendation: nickname in bold, the team in brackets on a second line (borrowed from
  UKPC: "Aimee (Tech)"), the cell in the team's colour (UKPC colour-codes the name column
  by team). Sorted A-Z (as our other tab, and UKPC: "Sorted A-Z"). No team: name only.

### D11. Where does the tab go, and its name?
- Recommendation: "Full overview", the third tab after "Individual schedules", made by
  `create_full_overview_sheet` in `writing/full_overview_sheet.py` (user's answer 1).
  Freeze panes at B3 (the name column and the two header rows).

### D12. Which tests (normally the user approves the list)?
- Recommendation: pure helpers first, each with its own tests, then the sheet:
  - `overview_days(problem) -> list[tuple[str, list[int]]]`: per day with demand its
    name and the blocks that get a column (D6);
  - `shift_text(post, first_block, block_after_last, settings) -> str` (D7);
  - `block_is_white(volunteer, block, problem) -> bool` (D8);
  - `split_at_day_boundaries(first_block, block_after_last) -> list[tuple[int, int]]`
    (D9);
  - the sheet: name, duplicate tab, header rows, separator column, name cells, shift
    cells (text, fill, alignment, border, font size), free cells, a shift across 06:00,
    freeze panes.

## After the first real-data renders

The first version (D1-D12) rendered well on the test workbook and on PCH. On UKPC three
problems showed up.

### D13. Posts (and teams) without a colour
On UKPC no post and no team has a colour, so every shift is a white box, hard to tell
from a free white cell.
- Options: (a) leave them white; (b) one fixed default colour for every post without one
  (like the planned "Default post colour" setting); (c) automatic colours: a post without
  a colour gets a palette colour shared by its group (or its own when it has no group),
  and the same for teams; (d) type colours into the UKPC input workbook.
- Recommendation: (c), with the palette taken from the task colours of the UKPC sheet
  itself (borrowed from UKPC: B4A7D6, EA9999, A4C2F4, B6D7A8, D0E0E3, D5A6BD, FBE69C,
  A2C4C9, F9CB9C). It follows the user's answer 3 ("what we don't have: their styling"),
  works for any workbook without typing, and a colour typed on Posts or Teams always
  wins. Only on this tab: the Individual schedules tab keeps "no colour = white" for now
  (to align later, possibly together with the planned "Default post colour" setting).
  (b) makes every shift the same colour; (d) only fixes one workbook.

### D14. Long post names in short shifts
UKPC post names are long ("Autographs & Photographs - Special Guest tables") and often
have the form "post - detail".
- Recommendation: break the post name after the first " - " ("Autographs & Photographs" /
  "Special Guest tables" / times), like UKPC's post / detail / times lines (borrowed from
  UKPC), and make the rows taller: 45 points instead of 36 (UKPC uses about 47), so four
  lines fit. Only the first " - " is broken: later ones stay in the text.

## The bonus: team tabs

### D15. What is a team tab?
The UKPC sheet has one tab per team, but those are not a filtered overview: they show the
team's *posts* in columns, time in rows, and the people as boxes inside (a team lead's
view: who is at my posts when). The READ ME calls them "Team Specific Views".
- Options: (a) the Full overview filtered to one team (one tab per team, same columns);
  (b) a UKPC-like post view per post group (closer to UKPC, but a new layout: post slot
  columns like the Schedule tab, boxes like the Individual schedules tab).
- Recommendation: (a) for this experiment: little new code (the overview is written by
  one helper that takes a list of volunteers), and every volunteer finds the whole team
  on one short page. (b) is the more interesting one for team leads; recommended for
  later, together with the planned "printable versions" of the Schedule tab (both are
  "the Schedule tab split per group, with boxes").

### D16. Details of the team tabs
- Tab name "Team <team>" (the prefix keeps them apart from our other tabs and groups them
  in the tab bar), cut to Excel's limit of 31 characters; characters Excel forbids in a
  tab name (`[ ] : * ? / \`) become "-".
- One tab per team that has volunteers, in the order of the Teams tab; volunteers without
  a team are only on the Full overview.
- The same columns as the Full overview (all days with demand), so the tabs line up.
- Written by `write_output` after the Full overview, always (no command line switch yet;
  the user wants the program to choose tabs later).

### D17. Command line tests that list every tab
Two overwrite tests in test_main.py compared the full list of tabs, so every new tab
broke them (the Full overview, now the team tabs of the test workbook).
- Options: (a) add the new tab names to the list again; (b) check only what these tests
  are about: the new output replaced the old file (its first tab is "Schedule", the old
  file only had "Old"). Which tabs an output has is tested in test_write_output.py.
- Recommendation: (b).

## Insights and lessons learned (written along the way)

- **Rendering beats guessing.** Excel over COM (`CopyPicture` + chart export) gives a PNG
  of any range in a few seconds. Two small experiments (merged vs `centerContinuous`, row
  heights and font sizes) settled D2 and D7 before any code was written, and the first
  render of real UKPC data found the two real problems (D13, D14) that no unit test
  would have: the tests checked what was asked, the picture showed what was missing.
- **The test workbook and PCH hid the UKPC problems.** Both have post and team colours
  and short post names. A second, different dataset is worth a lot for output work.
- **Mutation checks with a small script** (replace one line, run the new tests, restore)
  catch weak tests quickly: 33 mutations so far, all caught. Line endings need care: the
  repo is CRLF, the mutation strings are written with 
.
- **Don't run the test suite during a real-data run.** CP-SAT uses every core; with the
  tests running alongside, a UKPC run that normally finds a first schedule after ~1.5 min
  found none within 3 minutes (and the tests took over 2 minutes instead of 15 s).
- **Bash heredocs and Python escapes don't mix well.** Generating test code with
  `
` inside a heredoc broke twice; writing the code to a file with the Write tool and
  splicing it in is more reliable.
- **A mutation check also tests the reasoning behind a test.** The team order test said
  "Tech comes first on the Teams tab, although Ticketing comes first in the alphabet",
  but "Tech" < "Ticketing": the A-Z order and the Teams tab order were the same, so
  removing the Teams tab order went unnoticed. Fixed by choosing an order that differs
  from both the alphabet and the order of the volunteers.
- **`sed -i` in Git Bash turns CRLF into LF** (also in LOCAL_CLAUDE.md): it happened once
  anyway; `file` after every edit by script caught it before the commit.
