# pch-volunteer-scheduling

A tool to (semi-)automatically make the volunteer schedule for **PonyCon Holland**.

Making the schedule by hand takes about three days. This tool takes over the puzzle:
who works which post at what time, taking into account

- which posts need how many people, and when;
- which volunteers can do which post, and what they prefer;
- events volunteers (really) want to attend, so they get a break then;
- lunch and dinner breaks for everyone;
- not overworking anyone, and spreading the work fairly.

The puzzle itself is solved by [Google OR-Tools](https://developers.google.com/optimization)
(the CP-SAT solver). We describe the rules; the solver finds a schedule that follows them.

## Status

**Version 1.1 is done.** It makes a complete schedule from an input workbook: it follows
the hard rules (demand, skills, availability, work stretches, breaks, meal breaks,
maximum hours), makes the schedule nicer with weighted preferences (skills, round times,
longer stretches, a fair spread of hours, event wishes), and writes an Excel workbook with
a summary, a post schedule and individual schedules. It runs from the command line.

### Done

- [x] Project structure
- [x] Draft input workbook (made from the 2026 schedule, kept local)
- [x] Basic hard rules: every post gets exactly the people it needs, only qualified
      volunteers, nobody in two places at once
- [x] Work stretches (continuous work) between 1 and 3 hours, breaks of at least
      30 minutes; the limits are settings
- [x] Time across the whole weekend, including night shifts after midnight
- [x] Availability: volunteers are only scheduled when they are there (whole days or
      a time range)
- [x] Reading the input workbook, with clear errors for typos
- [x] Volunteers stay at their post during a work stretch (they only move on when
      their post needs fewer people)
- [x] Writing the schedule to Excel: a schedule per post with nicknames
- [x] Running it from the command line

### Version 1.0

Version 1.0 makes a schedule from the real input workbook that follows the main hard
rules (meal breaks come later), including a maximum number of hours per volunteer, run
from the command line. Details can then be fixed by hand.

- [x] Faster: a run on the real data takes seconds instead of minutes
- [x] A clear message when no schedule is possible, saying where it gets stuck
- [x] A maximum number of hours per volunteer, per day and in total
- [x] Warnings for likely mistakes in the input, e.g. a volunteer who can never be scheduled
- [x] A time limit for the solver, so a big run can't hang
- [x] First run on real data, compared with the hand-made 2026 schedule
- [x] Small tidy-ups: a clear error for a damaged workbook, a few extra tests

### Version 1.1

Version 1.1 makes the schedule nicer and easier to read.

- [x] Tidy the code into smaller parts (reading, solving, writing)
- [x] Nicer schedules: preferring what people are good at, shifts that start and end on
      the hour or half hour, fewer, longer shifts of preferably at most 2 hours, and a fair
      spread of work over the volunteers (staying at one post is a hard rule: people only
      move on when their post needs fewer people)
- [x] A nicer command line: it says when it has found a first schedule (and with
      `--verbose` every better one), Ctrl+C stops the search and keeps the best schedule so
      far, at the end it says whether the schedule is the best possible, and if not, how
      much better the best possible could be, and it prints a short summary of the
      schedule; `--version` shows the version
- [x] A summary of every schedule: hours per volunteer, fair share, who got no shift,
      work during wished events, work stretches, post switches and the penalty of each soft
      rule; on screen after the run and on a Summary tab (the first tab), with graphs of the
      hours worked, the hours per team, each volunteer's hours above or below their fair
      share, the penalty per soft rule, and how the penalty fell while searching
- [x] Individual schedules in the output: per volunteer their shifts, in the colours of
      their posts and teams; plus a full overview (everyone's weekend on one row) and a tab
      per team
- [x] A nicer post schedule: post colours in the header, fitting column widths, grey where
      a post is closed or needs fewer people, a line between days, meal times highlighted
      (meal times per day in the Settings)
- [x] Meal breaks: everyone gets a break in each meal window (meal windows and break
      lengths per meal in the Settings), with a clear message when a break can't fit
- [x] More clear messages before solving, for posts only one or two people can do: someone
      who would have to work longer than the maximum or through a meal window, or too few
      people to cover a post and still all take their meal break
- [x] Event wishes: volunteers are spared during events they REALLY want or would like
      to attend (Events and Wishes tabs; reading the form answers directly comes later)

### Next: version 1.2 and later

- [ ] Shifts placed by hand are kept (the Fixed tab), e.g. to re-run after a change
      without reshuffling everyone, or for shifts agreed in advance (next up)
- [ ] Maybe: check any schedule against the rules, also one changed by hand afterwards
- [ ] More output: a "no double booking" check tab
- [ ] More output: an "Assignments" tab, one row per shift with room for notes; later
      also read back in, to check or change an existing schedule
- [ ] Choose the times the schedule shows (e.g. 08:00-02:00), instead of only the open hours
- [ ] More command line options
- [ ] All input errors shown at once, instead of stopping at the first one
- [ ] Maybe: also read `.ods` files (LibreOffice / Nextcloud); for now save as `.xlsx`
- [ ] A small program with a window: pick the input workbook, start a run, see errors

## How it works

```
Input workbook (.xlsx)  (later also the form answers, .csv)
                  │
                  ▼
        scheduler/reading/     reads each tab, checks for typos
                  │
                  ▼
        scheduler/model.py     plain data: volunteers, posts, demand, settings
                  │
                  ▼
        scheduler/solving/     checks the input, builds a CP-SAT model with the
                               rules (one function each) and solves it
                  │
                  ▼
        scheduler/writing/     writes the output workbook (.xlsx)
```

The input workbook has these tabs: ReadMe, Settings, Volunteers, Teams, Posts, Skills,
Events, Demand, Wishes and Fixed. The ReadMe tab inside the workbook explains each one.
Time is planned in 15-minute blocks; times after midnight belong to the convention day
before (Saturday 01:00 is the Saturday night).

## Using the scheduler

### 1. Install (once)

You need Windows with **Python 3.14** (not 3.15 yet: OR-Tools has no version for it).
Download this repository (or `git clone` it), then in PowerShell:

```powershell
cd C:\repos\pch-volunteer-scheduling
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Every time you open a new PowerShell window, first go to the folder and run
`.venv\Scripts\activate` again.

### 2. Fill in the input workbook

Start from a copy of `templates/VolunteerInput_template.xlsx` (keep the copy **outside**
this folder: it will contain volunteer names). Save it as `.xlsx`; LibreOffice and
Nextcloud can do that too. The ReadMe tab inside the workbook explains every tab; in short:

| Tab | What you fill in |
|---|---|
| Settings | The convention days, work stretch and break lengths, meal windows per day (e.g. "Saturday lunch" = `12:00-14:00`), maximum hours, and the weights of the preferences (see step 6). Start with the template's values. |
| Volunteers | One row per volunteer: nickname, team, and per day `yes` (the whole day), `no`, or a time range such as `08:00-18:00`. Optional: maximum hours per day / in total (empty = the Settings default, `none` = no limit). |
| Teams | One row per team, with an optional colour such as `#C9DAF8`. |
| Posts | One row per post, with an optional group and colour. |
| Skills | Who may do which post: empty = never, 1 = can do it, 2 = good at it, 3 = main role. |
| Events | The programme: a code (at least three capital letters/digits, e.g. `OPN`), name, room, day, start and end. |
| Demand | How many people each post needs, per 15 minutes. Empty or 0 = closed. |
| Wishes | Per volunteer the events they want to attend: nickname, event code, `Really` or `Like`. |
| Fixed | Not used yet (planned for version 1.2); leave it empty. |

Times after midnight belong to the convention day before: Saturday `01:00` is the
Saturday night. A few columns are there for later and are not read yet ("Form name
contains" on Volunteers, the shift columns on Posts, "Shift start step" on Settings).

### 3. Make a schedule

```powershell
python -m scheduler C:\path\to\input.xlsx C:\path\to\output.xlsx
```

The scheduler reads the workbook, checks it, and starts searching. You see the time of
each step. As soon as it has found a first schedule it says so, and then keeps looking for
better ones until the time limit (10 minutes by default). **Press Ctrl+C** at any moment
after the first schedule to stop and keep the best one so far. At the end it writes the
output and prints a summary.

| Option | What it does |
|---|---|
| `--time-limit 30` | Search for 30 minutes instead of 10. Most of the improvement usually comes in the first 5 to 10 minutes. |
| `--overwrite` | Replace an existing output file without asking. |
| `--verbose` | Also show every better schedule while it searches. |
| `--version` | Show the scheduler version and the workbook format version it reads. |
| `--debug-time` | Show how long each step takes (for finding slow parts). |
| `--help` | Show all options. |

Close the output file in Excel before a run: an open file can't be overwritten (the
scheduler tells you so before it starts searching).

### 4. Read the output

The output workbook opens on the **Summary** tab:

- **Summary:** the summary lines (hours per volunteer, fair share, who got no shift,
  work during wished events, work stretches, post switches, penalty per rule), then
  tables with charts: hours worked, hours per team, each volunteer's hours above or below
  their fair share, the penalty per rule, and how the search went.
- **Post schedule:** one column per post (numbered when a post needs several people),
  one row per 15 minutes; grey where a post is closed or needs fewer people.
- **Individual schedules:** one column per volunteer, one row per half hour, each shift as
  a box in its post's colour; times that don't fall on the half hour are shown in bold.
- **Individual schedules (UKPC):** the same, one row per volunteer, plus a tab per team.

The schedule is a proposal: change it by hand where you know better (a re-run will
reshuffle everything until fixed shifts arrive in version 1.2).

### 5. When something goes wrong

- **An error about the workbook** (e.g. `Volunteers, row 7 (Mock Mane), Saturday: Availability
  'yse' is not 'yes', 'no' or a time range like 08:00-18:00.`) names the tab, the row and the value. Fix it and
  run again. The run stops at the first error.
- **"No schedule possible"** means the rules can't all be met. Before searching, the
  scheduler checks for common causes and lists them, e.g. a post that needs more people
  than are qualified and available, someone who would have to work longer than the
  maximum stretch, or a meal break that doesn't fit. If it finds no specific cause, look
  at the Demand, Skills and availability around the busiest times.
- **"No schedule found within the time limit"** means it needs more time: try a longer
  `--time-limit`.
- **Warnings** (e.g. a volunteer who can never be scheduled) don't stop the run, but
  usually point at a mistake in the input.

### 6. Tune the schedule

Every preference is a **weight** on the Settings tab: points for each time something
unwanted happens. The scheduler looks for the schedule with the fewest points in total, so
a higher weight makes that preference more important. All weights are optional (an empty
or missing row = the default).

| Settings row | Default | Points for |
|---|---|---|
| Weight: miss a REALLY-want event | 100 | every 15 minutes worked during an event the volunteer REALLY wants to attend |
| Weight: miss a like-to-attend event | 20 | every 15 minutes worked during an event they would like to attend |
| Weight: skill score 1 / 2 / 3 | 6 / 2 / 0 | every 15 minutes at a post with that skill score |
| Weight: start or end off the half hour | 10 | every work stretch that starts or ends on :15 or :45 |
| Weight: work stretch | 20 | every work stretch (fewer, longer stretches) |
| Weight: work stretch longer than preferred | 6 | every 15 minutes beyond the preferred maximum stretch (2 hours) |
| Weight: work above fair share | 20 | every 15 minutes someone works above their fair share |

The last summary line ("Penalty per rule") and the chart on the Summary tab show how many
points each preference cost, and for the work stretches how much of that no schedule can
avoid. Change one weight at a time, run again with the same time limit, and compare the
summaries. Runs differ a little each time, so judge clear trends, not small differences.

## Fairness and event wishes

Volunteers can say which events they REALLY want or would like to attend (the Wishes
tab). The scheduler then tries hard not to schedule them during those events: a wish
weighs far more than spreading the hours evenly (by default 100 or 20 points per 15
minutes worked during a wished event, against 20 points per 15 minutes someone works above
their fair share). What we learned from a test on real data of one convention (about 45
volunteers, 2026), so you can judge your own schedules:

- **Wishes are respected.** With the wishes rule, nobody worked during an event they
  wished for (before: about 50 volunteer-hours did).
- **The work moves to people without wishes.** On average they did about half an hour
  more, and in slightly more, shorter pieces; volunteers with many wishes did a bit less
  than their fair share. Early and night work were not shifted onto anyone.
- **Skills matter more than wishes.** Even without the wishes rule, some volunteers
  worked a little less than their fair share. The fair share only looks at *when*
  someone is available, but the scheduler can only use people where they are qualified:
  someone with fewer posts on the Skills tab (or fewer posts they're good at) simply
  has less work they can do. This is not a judgement of the volunteer; it often just
  means they are newer, or the Skills tab is incomplete for them.
- **The weight of the fair share matters.** With 4 points per 15 minutes above the fair
  share, hours ranged from 2 to 13: giving a block to someone with skill score 3 instead
  of 1 saves 6 points, so the "best" volunteers got the extra work. With 20 (the default
  since version 1.1) hours ranged from 4.5 to 10.5 and nearly everyone was within an hour
  of their share, at the cost of a few more, shorter stretches. Posts that only a few
  people can do (e.g. drivers, security) still make those few work somewhat more.
- **Advice:** limit the number of wishes per volunteer in the form (we use at most 3
  REALLY and 5 like-to-attend), so a long list of wishes doesn't turn into a much lighter
  schedule than someone who is fine with anything. Keep the Skills tab complete: every
  post someone can do widens what the scheduler can give them.

## Project structure

```
pch-volunteer-scheduling/
├── ReferenceDocuments/      real data, NOT in git (see Privacy)
├── scheduler/
│   ├── __main__.py          the command line (python -m scheduler ...)
│   ├── errors.py            the error types
│   ├── debug.py             debug output (--debug-time)
│   ├── model.py             data classes and time helpers
│   ├── summary.py           the summary of a schedule (on screen and on the Summary tab)
│   ├── reading/             reads the input workbook, one module per tab
│   ├── solving/             checks the input, the rules, builds and solves the schedule
│   └── writing/             writes the output workbook, one module per tab
├── templates/               an empty input workbook to start from
├── tests/
│   ├── command_line/        tests of the command line
│   ├── data/                small made-up input workbook for the tests
│   ├── model/               tests of the data classes and time helpers
│   ├── reading/             tests of reading the input workbook
│   ├── solving/             tests of the solver and its rules
│   ├── writing/             tests of writing the output workbook
│   ├── test_debug.py
│   └── test_summary.py
├── requirements.txt
└── README.md
```

## Privacy

The form answers contain e-mail addresses and real names, and the schedules contain
everyone's nicknames. **No real volunteer data goes into this repository.**
`.gitignore` excludes `ReferenceDocuments/` and all `.ods`, `.xlsx` and `.csv` files.
The tests only use small, made-up examples.

## Development

This project is built test-first: for every step we first write tests that describe the
new behaviour, see them fail, then write just enough code to make them pass.

### Code style

Python 3.14, type hints on every function, lines of at most 100 characters (checked with
`python -m pycodestyle --max-line-length=100 scheduler tests`), plain loops rather than
clever one-liners. Imports come in three groups separated by a blank line: standard
library, third party (openpyxl, ortools, pytest), then `scheduler`. Within a group,
`import x` lines come first, then `from x import ...` lines, both alphabetical by module;
one line per module (wrapped in parentheses when long); no aliases, no `import *`. The
error types are always imported from `scheduler.errors`.

### Setup

See [Using the scheduler](#using-the-scheduler), step 1. Keep real input and output
outside the repository: they contain volunteer names.

### Running the tests

```powershell
python -m pytest
```

## License

GPL-3.0, see [LICENSE](LICENSE).
