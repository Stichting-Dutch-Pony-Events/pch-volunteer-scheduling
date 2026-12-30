"""The command line: python -m scheduler input.xlsx output.xlsx [--overwrite] [--debug-time]
[--time-limit MINUTES] [--verbose]; python -m scheduler --version

Python runs this file when you type "python -m scheduler". All the work happens in main(),
which takes the arguments as a list, so the tests can call it directly without a terminal.
"""
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

from scheduler.debug import set_debug_time
from scheduler.errors import NoScheduleFound, TimeLimitReached, WorkbookError
from scheduler.model import Schedule, SearchPoint
from scheduler.reading.settings import WORKBOOK_FORMAT_VERSION
from scheduler.reading.workbook import read_problem
from scheduler.solving.checks import find_warnings
from scheduler.solving.solver import solve
from scheduler.summary import summary_lines
from scheduler.writing.output import write_output

# The version of this release of the scheduler, shown by --version (raise it with each
# release; the workbook format version is separate, see reading/settings.py).
SCHEDULER_VERSION = "1.1"

# Without --time-limit, the solver stops after this many minutes.
DEFAULT_TIME_LIMIT_MINUTES = 10


def main(arguments: list[str]) -> int:
    """Read the input workbook, show warnings, solve it, write the output and print a short
    summary of the schedule (summary_lines). Returns the exit code.

    Warnings (likely mistakes in the input, find_warnings) are printed here and the run
    carries on: showing things to the user is the command line's job, so the core
    functions (reading, checking, solving, writing) never print. The checks that stop a
    run are different: they are part of solve() and raise a child of NoScheduleFound, which
    travels up by itself to every caller of solve().

    0 = schedule written, 1 = something went wrong (a clear message is printed to stderr).
    Cheap checks come first, so a wrong output name doesn't wait for the solver: the output
    must be .xlsx, must not be the input file, and its folder must exist. An existing output
    is only overwritten after the user answers y/yes, or with --overwrite.
    """
    # 1. Read the arguments with argparse.
    #    First describe what the command expects; the texts are shown by --help.
    parser = argparse.ArgumentParser(
        prog="python -m scheduler",
        description="Makes a volunteer schedule from an input workbook.")
    # Without dashes: positional arguments, required and in this order.
    parser.add_argument("input", help="the input workbook (.xlsx)")
    parser.add_argument("output", help="the output workbook to write (.xlsx)")
    # With dashes: optional. store_true = True when typed, False when not.
    parser.add_argument("--overwrite", action="store_true",
                        help="replace an existing output file without asking")
    parser.add_argument("--debug-time", action="store_true",
                        help="print timing details while running")
    parser.add_argument("--time-limit", type=_positive_whole_number,
                        default=DEFAULT_TIME_LIMIT_MINUTES, metavar="MINUTES",
                        help="stop the solver after this many minutes "
                             f"(default: {DEFAULT_TIME_LIMIT_MINUTES})")
    parser.add_argument("--verbose", action="store_true",
                        help="also report every better schedule while solving")
    parser.add_argument("--ukpc", action="store_true",
                        help="UK PonyCon style: one row per volunteer, plus a tab per team, "
                             "instead of the default Individual schedules tab")
    # action="version": argparse prints the text and stops (exit code 0) as soon as it sees
    # --version, before it checks that input and output were given.
    parser.add_argument("--version", action="version",
                        version=f"PCH volunteer scheduler {SCHEDULER_VERSION} "
                                f"(workbook format version {WORKBOOK_FORMAT_VERSION})")

    # Then let argparse read the words. On missing or unknown arguments it prints the
    # usage and stops the program itself (SystemExit, code 2), so we never get further.
    options = parser.parse_args(arguments)

    # Always set the switch, also to False, so every run starts in a known state.
    # (argparse turns the dash into an underscore: --debug-time -> options.debug_time.)
    set_debug_time(options.debug_time)

    # Not called input/output: input() is Python's own function, which we need in step 3.
    input_path = Path(options.input)
    output_path = Path(options.output)

    # 2. Cheap checks on the output, before the slow work.
    if output_path.suffix.lower() != ".xlsx":
        print(f"The output {output_path} must be an .xlsx file.", file=sys.stderr)
        return 1

    # resolve() makes the full path, so "in.xlsx" and ".\in.xlsx" count as the same file.
    if input_path.resolve() == output_path.resolve():
        print(f"The output {output_path} is the input file; choose another name.",
              file=sys.stderr)
        return 1

    if not output_path.parent.is_dir():
        print(f"The output folder {output_path.parent} does not exist.", file=sys.stderr)
        return 1

    # 3. An existing output must be writable (not open in Excel), and is only overwritten
    #    after a y/yes (Enter = no), or with --overwrite.
    if output_path.exists():
        # Open for appending ("ab") and close again without writing: the content stays as
        # it is, but a file locked by Excel raises PermissionError. ("ab" would create a
        # missing file, hence only for an existing one.) Step 4 still catches the file
        # being opened during solving.
        try:
            with open(output_path, "ab"):
                pass
        except PermissionError:
            print(f"Cannot write {output_path}: is it open in Excel? Close it and try again.",
                  file=sys.stderr)
            return 1

    if output_path.exists() and not options.overwrite:
        answer = input(f"{output_path} already exists. Overwrite it? [y/N] ")
        if answer.strip().lower() not in ["y", "yes"]:
            print("Nothing written.", file=sys.stderr)
            return 1

    # 4. The slow work: read, solve, write. Each error gives one line on stderr (no
    #    traceback) and exit code 1. Each step first says what it does, with the time.
    try:
        _say(f"Reading {input_path}")
        problem = read_problem(path=input_path)
        # Likely mistakes in the input: shown, but the run carries on.
        for line in find_warnings(problem=problem):
            _say(f"Warning: {line}")
        _say("Solving (this can take a few minutes; press Ctrl+C to stop)")
        solving_started = time.perf_counter()   # a stopwatch: only differences matter
        # Every better schedule only with --verbose (None = solve tells nobody).
        on_better_schedule = _say_better_schedule_message if options.verbose else None
        schedule = solve(problem=problem, time_limit_seconds=options.time_limit * 60,
                         on_first_schedule=_say_first_schedule_message,
                         on_stopping=_say_stopping, on_better_schedule=on_better_schedule)
        solving_seconds = time.perf_counter() - solving_started
        _say(solved_message(schedule, solving_seconds, options.time_limit * 60))
        _say(f"Writing {output_path}")
        write_output(problem=problem, schedule=schedule, path=output_path, ukpc=options.ukpc)
    except WorkbookError as error:
        # Its message already names the tab and row.
        print(error, file=sys.stderr)
        return 1
    except NoScheduleFound as error:
        print(f"No schedule possible: {error}", file=sys.stderr)
        return 1
    except TimeLimitReached as error:
        # Not "no schedule possible": one may exist, the solver just needs more time.
        print(f"{error} Try again with a longer limit, e.g. --time-limit "
              f"{options.time_limit * 2}.", file=sys.stderr)
        return 1
    except PermissionError:
        print(f"Cannot write {output_path}: is it open in Excel? Close it and try again.",
              file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Stopped by Ctrl+C. No schedule written.", file=sys.stderr)
        return 1

    # 5. Done: say where the schedule is, then a short summary of it.
    _say(f"Schedule written to {output_path}")
    _say("Summary:")
    for line in summary_lines(problem=problem, schedule=schedule):
        _say(f"  {line}")
    return 0


def format_duration(seconds: float) -> str:
    """A duration as text: under a minute "3.2 s", from a minute on "5 min 12 s"."""
    if seconds < 60:
        return f"{seconds:.1f} s"

    # Round to whole seconds first, so 119.6 becomes 2 min 0 s and not 1 min 60 s.
    whole_seconds = round(seconds)
    minutes = whole_seconds // 60
    rest = whole_seconds % 60
    return f"{minutes} min {rest} s"


def first_schedule_message(seconds: float, penalty: int) -> str:
    """The line printed as soon as CP-SAT finds its first schedule, e.g. "Found a first
    schedule after 12.0 s (penalty 2,345); now looking for better ones. Press Ctrl+C to stop
    and keep the best schedule so far." Public because it is tested on its own.
    """
    return (f"Found a first schedule after {format_duration(seconds)} (penalty {penalty:,}); "
            "now looking for better ones. "
            "Press Ctrl+C to stop and keep the best schedule so far.")


def _say_first_schedule_message(seconds: float, penalty: int) -> None:
    """Print the first schedule line; solve() calls this while CP-SAT searches on"""
    _say(first_schedule_message(seconds, penalty))


def better_schedule_message(point: SearchPoint) -> str:
    """The line printed with --verbose for every better schedule CP-SAT finds, e.g. "Better
    schedule after 1 min 12 s: penalty 6,120 (the best possible has a penalty of at least
    2,750)." Public because it is tested on its own.
    """
    return (f"Better schedule after {format_duration(point.seconds)}: penalty "
            f"{point.penalty:,} (the best possible has a penalty of at least "
            f"{point.lowest_possible_penalty:,}).")


def _say_better_schedule_message(point: SearchPoint) -> None:
    """Print the better schedule line; solve() calls this while CP-SAT searches on."""
    _say(better_schedule_message(point))


def _say_stopping() -> None:
    """Print the stopping line; solve() calls this when Ctrl+C asks CP-SAT to stop."""
    _say("Stopping the search; this can take a few seconds.")


def solved_message(schedule: Schedule, solving_seconds: float, time_limit_seconds: int) -> str:
    """The line printed after solving: how long it took and how good the schedule is.

    Proven optimal: "Solved, this took .... This is the best possible schedule (penalty N)."
    Otherwise CP-SAT stopped early: "Time limit reached after ..." when solving took at
    least the time limit (with the advice to use a longer --time-limit), else "Stopped
    after ..." (Ctrl+C); then the penalty, the lowest possible penalty and how much better
    the best possible could be ("less than 1%" below 1%, left out when the lowest possible
    penalty is 0). Penalties get a thousands separator (1,234). Public because it is tested
    on its own.
    """
    # Proven optimal: a short message, nothing more to say.
    if schedule.proven_optimal:
        return (f"Solved, this took {format_duration(solving_seconds)}. "
                f"This is the best possible schedule (penalty {schedule.penalty:,}).")

    # solving_seconds includes building the model, so a run that reached the time limit
    # always took at least that long; less means the user stopped it with Ctrl+C.
    if solving_seconds >= time_limit_seconds:
        how_it_ended = f"Time limit reached after {format_duration(solving_seconds)}. "
        advice = " A longer --time-limit may find a better one."
    else:
        how_it_ended = f"Stopped after {format_duration(solving_seconds)}. "
        advice = ""

    best_found = f"This is the best schedule found (penalty {schedule.penalty:,}); "

    # A lowest possible penalty of 0 means CP-SAT has proven nothing yet: no percentage.
    if schedule.lowest_possible_penalty == 0:
        best_possible = "the best possible has a penalty of at least 0."
    else:
        # How much lower the best possible penalty could be, as a percentage of this one.
        difference = schedule.penalty - schedule.lowest_possible_penalty
        percentage = (difference / schedule.penalty) * 100

        # Rounded, this would say "at most 0% better".
        if percentage < 1.0:
            best_possible = (f"the best possible has a penalty of at least "
                             f"{schedule.lowest_possible_penalty:,} (less than 1% better).")
        else:
            best_possible = (f"the best possible has a penalty of at least "
                             f"{schedule.lowest_possible_penalty:,} "
                             f"(at most {round(percentage)}% better).")

    return how_it_ended + best_found + best_possible + advice


def _say(message: str) -> None:
    """Print a progress message to normal output, starting with the time: [14:03:12] ...

    flush=True shows the line right away; otherwise Python may hold it back until the
    program ends, and you would not see "Solving" while it is solving.
    """
    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] {message}", flush=True)


def _positive_whole_number(text: str) -> int:
    """Turn the text after --time-limit into a whole number of at least 1, for argparse."""
    try:
        number = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"{number} is not at least 1")
    return number


if __name__ == "__main__":
    # sys.argv[0] is the program itself; the rest are the words typed after it.
    sys.exit(main(sys.argv[1:]))
