"""The volunteer scheduler: an input workbook in, a schedule workbook out.

Where to find what, in the order a run goes through them:

    __main__.py   the command line (python -m scheduler input.xlsx output.xlsx): main()
    reading/      reads the input workbook into a Problem: workbook.py (read_problem), one
                  module per tab, cells.py (helpers shared by the readers)
    solving/      checks the problem, builds the CP-SAT model and solves it: solver.py
                  (solve), checks.py (check_problem, find_warnings), variables.py,
                  hard_rules.py, soft_rules.py
    writing/      writes the output workbook: output.py (write_output), one sheet_<tab>.py
                  module per tab, colours.py and layout.py (shared by the tabs)
    summary.py    a short summary of the schedule (summary_lines): printed after a run and
                  shown on the Summary tab

Used by all of them:

    model.py      the data (Volunteer, Post, Settings, Problem, Schedule) and the time
                  helpers (block_of, day_and_time_of, day_of, all_blocks)
    errors.py     the error types (WorkbookError, NoScheduleFound and its children)
    debug.py      the --debug-time switch (set_debug_time) and debug_print()
"""
