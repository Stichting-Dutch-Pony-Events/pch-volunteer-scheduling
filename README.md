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

Version 1.0 is done: it makes a schedule from the real input workbook that follows the
hard rules, run from the command line (input workbook in, schedule in Excel out).
Version 1.1 is in development.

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

### Roadmap to version 1.0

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

### Roadmap to version 1.1

Version 1.1 makes the schedule nicer and easier to read.

- [x] Tidy the code into smaller parts (reading, solving, writing)
- [ ] Nicer schedules: shifts start and end on the hour or half hour, staying at one
      post, preferring what people are good at, shifts of preferably at most 2 hours,
      and a fair spread of work over the volunteers (done so far: preferring what people
      are good at, shifts that start and end on the hour or half hour, fewer, longer
      shifts of preferably at most 2 hours, and a fair spread of work; staying at one post
      is a hard rule: people only move on when their post needs fewer people)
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

### Later

- [ ] Maybe: shifts placed by hand are kept, e.g. to re-run after a change without
      reshuffling everyone (to decide after the first real run)
- [x] Meal breaks: everyone gets a break in each meal window (meal windows and break
      lengths per meal in the Settings), with a clear message when a break can't fit
- [x] More clear messages before solving, for posts only one or two people can do: someone
      who would have to work longer than the maximum or through a meal window, or too few
      people to cover a post and still all take their meal break
- [ ] Maybe: check any schedule against the rules, also one changed by hand afterwards
- [x] Event wishes: volunteers are spared during events they REALLY want or would like
      to attend (Events and Wishes tabs; reading the form answers directly comes later)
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

## Fairness and event wishes

Volunteers can say which events they REALLY want or would like to attend (the Wishes
tab). The scheduler then tries hard not to schedule them during those events: a wish
weighs far more than spreading the hours evenly (by default 100 or 20 points per 15
minutes worked during a wished event, against 4 points per 15 minutes someone works above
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

### Setup (Windows)

Requires Python 3.14 (OR-Tools has no wheels for 3.15 yet).

```powershell
cd C:\repos\pch-volunteer-scheduling
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Making a schedule

```powershell
python -m scheduler input.xlsx output.xlsx
```

Reads the input workbook, makes a schedule and writes it to `output.xlsx` (tab
"Summary", the one the file opens on: the summary below, with graphs of the hours worked,
the hours per team, the fair share per volunteer, the penalty per soft rule and the search; "Post schedule": one
column per post, one row per 15 minutes; "Individual schedules": one column per
volunteer; "Individual schedules (UKPC)": one row per volunteer, plus a tab per team). If
the output already exists you are asked before it is overwritten; add `--overwrite` to
skip that question. The solver stops after 10 minutes; give it more (or less) time with e.g.
`--time-limit 30` (in minutes). As soon as it has found a first schedule it says so and
keeps looking for better ones; press Ctrl+C to stop it then and write the best schedule
found so far (Ctrl+C before that stops without writing anything). At the end it says
whether the schedule is the best possible, and prints a short summary: hours per
volunteer, who is more than an hour above or below their fair share, who got no shift,
hours worked during wished events, work stretches, post switches and how much of the
penalty each soft rule caused and how much of it no schedule can avoid (handy when tuning
the weights).
Add `--verbose` to see every better schedule while it searches.
`python -m scheduler --version` shows the scheduler version and the workbook format version
it reads; `python -m scheduler --help` shows all options. Keep real input and output outside the repository: they contain volunteer names.

### Running the tests

```powershell
python -m pytest
```

## License

GPL-3.0, see [LICENSE](LICENSE).
