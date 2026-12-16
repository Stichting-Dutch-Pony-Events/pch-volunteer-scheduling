"""Generate a made-up input workbook in the shape of PonyCon Holland.

Not part of the scheduler and not a test: a tool to make tests/data/large_input.xlsx, a
workbook big enough to time the solver on (45 volunteers, 28 posts, three days, 34 events
and the wishes for them). Everything in it is made up: volunteers are "Volunteer 01" to
"Volunteer 45", the events have invented names. Only the *shape* follows the real PonyCon
Holland 2026 input (measured on 2026-12-16): team sizes, who can do which post, when the
posts are open and how many people they need, the programme per room, and how many wishes
volunteers have (capped at 3 REALLY and 5 like-to-attend, the limits planned for the form).

The posts, demand and programme are written out by hand below; the volunteers (skills,
availability, wishes) are drawn at random with a fixed seed, so running this again gives
exactly the same workbook. Change SEED for another set of volunteers.

Run from the project folder:
    python -m tools.generate_large_example [output.xlsx]
"""
import random
import sys
from pathlib import Path

import openpyxl

from scheduler.model import Settings, block_of, day_and_time_of

TEMPLATE = Path("templates/VolunteerInput_template.xlsx")
DEFAULT_OUTPUT = Path("tests/data/large_input.xlsx")
SEED = 2026
DAYS = ("Friday", "Saturday", "Sunday")
SETTINGS = Settings(days=DAYS)

# Teams: (name, colour, how many volunteers). One more volunteer has no team at all.
TEAMS = [("Ticketing", "C9DAF8", 3),
         ("Infobooth", "D9EAD3", 6),
         ("Gopher", "FFF2CC", 15),
         ("Security", "F4CCCC", 10),
         ("Tech", "D9D2E9", 5),
         ("Drivers", "FCE5CD", 5)]
VOLUNTEERS_WITHOUT_TEAM = 1
NUMBER_OF_VOLUNTEERS = sum(count for _, _, count in TEAMS) + VOLUNTEERS_WITHOUT_TEAM  # 45

# Posts: (post, group, colour, open to everyone). A team's own posts (group == team) are
# its members' main role (skill score 3). An open post can be done by every volunteer
# (mostly score 1, sometimes 2); a closed post only by its own team (plus EXTRA_QUALIFIED).
# Four posts have no demand at all, as in the real workbook (kept for other years).
POSTS = [("Tickets", "Ticketing", "C9DAF8", True),
         ("Badge pre-check-in", "Ticketing", "C9DAF8", True),
         ("Infobooth", "Infobooth", "D9EAD3", False),
         ("Vendorguarding", "Gopher", "FFF2CC", True),
         ("AD Vendorhall guarding", "Security", "F4CCCC", False),
         ("Question vetting / Manestage clean", "Gopher", "FFF2CC", True),
         ("Event setup - Panel room", "Tech", "D9D2E9", False),
         ("Event setup - Workshop room", "Tech", "D9D2E9", False),
         ("Event assistance - Panel", "Gopher", "FFF2CC", True),
         ("Event assistance - Workshop", "Gopher", "FFF2CC", True),
         ("Signing / Chill room", "Gopher", "FFF2CC", True),
         ("Ticket check - Manestage", "Gopher", "FFF2CC", True),
         ("Ticket check - Stairs", "Gopher", "FFF2CC", True),
         ("Ticket check - Balcony", "Gopher", "FFF2CC", True),
         ("Driving", "Drivers", "FCE5CD", False),
         ("Security - Downstairs", "Security", "F4CCCC", False),
         ("Security - Upstairs", "Security", "F4CCCC", False),
         ("Security - Mane Hall", "Security", "F4CCCC", False),
         ("Security - Panel room", "Security", "F4CCCC", False),
         ("Security - Extra", "Security", "F4CCCC", False),
         ("GoH Security 1", "Security", "F4CCCC", False),
         ("GoH Security 2", "Security", "F4CCCC", False),
         ("Evening games", "General", "E6E6E6", True),
         ("Decoration", "General", "E6E6E6", True),
         ("Dinner help", "General", "E6E6E6", True),
         ("Music ticket check", "General", "E6E6E6", True),
         ("Teardown", "General", "E6E6E6", True),
         ("Post-con cleanup", "General", "E6E6E6", True)]

# Closed posts that a few volunteers outside the team can do too: post -> (how many, score).
EXTRA_QUALIFIED = {"Infobooth": (1, 1),
                   "AD Vendorhall guarding": (3, 2)}

# Chance that a volunteer is "good at" (score 2) an open post that is not their team's.
CHANCE_OF_SCORE_2 = 0.1

# The demand: (post, day, start, end, people needed). End is not included; times after
# midnight belong to the day before (Saturday "22:00", "02:00" = Saturday night). A later
# line for the same post and time replaces an earlier one, so a long line can be followed
# by a busier or quieter piece. Friday is light (badges, a few evening tasks), Saturday is
# the busy day, Sunday ends with teardown and cleanup.
CONVENTION = [
    # Friday: decoration, badge pre-check-in before and after dinner, music ticket check.
    ("Decoration", "Friday", "12:00", "13:00", 2),
    ("Badge pre-check-in", "Friday", "16:00", "18:30", 4),
    ("Badge pre-check-in", "Friday", "20:00", "22:00", 4),
    ("Dinner help", "Friday", "18:00", "19:00", 1),
    ("Music ticket check", "Friday", "20:00", "23:00", 2),

    # Tickets: only the morning rush, the badges were mostly done on Friday.
    ("Tickets", "Saturday", "09:00", "11:00", 2),
    ("Tickets", "Sunday", "09:30", "11:30", 2),

    # Infobooth: most of the day, busier around the opening.
    ("Infobooth", "Saturday", "09:30", "22:00", 2),
    ("Infobooth", "Saturday", "11:00", "13:00", 3),
    ("Infobooth", "Saturday", "15:00", "15:30", 1),
    ("Infobooth", "Saturday", "20:00", "22:00", 1),
    ("Infobooth", "Sunday", "09:30", "15:00", 2),
    ("Infobooth", "Sunday", "09:30", "11:30", 3),

    # Vendor hall: guarding during the day, the after-dark vendor hall in the evening.
    ("Vendorguarding", "Saturday", "10:00", "16:00", 3),
    ("Vendorguarding", "Saturday", "16:00", "17:30", 2),
    ("Vendorguarding", "Saturday", "17:30", "19:00", 1),
    ("Vendorguarding", "Sunday", "09:30", "14:30", 3),
    ("AD Vendorhall guarding", "Saturday", "19:00", "23:00", 3),

    # Around the main stage: vetting questions before a show, cleaning after it.
    ("Question vetting / Manestage clean", "Saturday", "10:00", "11:00", 2),
    ("Question vetting / Manestage clean", "Saturday", "12:00", "13:00", 2),
    ("Question vetting / Manestage clean", "Saturday", "13:30", "14:30", 2),
    ("Question vetting / Manestage clean", "Saturday", "15:00", "16:00", 2),
    ("Question vetting / Manestage clean", "Sunday", "11:00", "12:00", 1),
    ("Question vetting / Manestage clean", "Sunday", "12:30", "13:00", 1),
    ("Question vetting / Manestage clean", "Sunday", "13:30", "14:30", 2),

    # Tech: setting up the panel and workshop rooms between events (short pieces).
    ("Event setup - Panel room", "Saturday", "11:00", "13:00", 1),
    ("Event setup - Panel room", "Saturday", "13:30", "14:30", 1),
    ("Event setup - Panel room", "Saturday", "15:00", "16:00", 1),
    ("Event setup - Panel room", "Saturday", "16:30", "17:30", 1),
    ("Event setup - Panel room", "Saturday", "19:00", "20:00", 1),
    ("Event setup - Panel room", "Sunday", "10:00", "11:00", 1),
    ("Event setup - Panel room", "Sunday", "11:30", "12:30", 1),
    ("Event setup - Panel room", "Sunday", "13:00", "14:00", 1),
    ("Event setup - Workshop room", "Saturday", "11:00", "12:30", 1),
    ("Event setup - Workshop room", "Saturday", "13:30", "14:30", 1),
    ("Event setup - Workshop room", "Saturday", "15:30", "16:30", 1),
    ("Event setup - Workshop room", "Saturday", "17:30", "18:00", 1),
    ("Event setup - Workshop room", "Sunday", "10:30", "11:00", 1),
    ("Event setup - Workshop room", "Sunday", "12:00", "12:30", 1),
    ("Event setup - Workshop room", "Sunday", "13:00", "14:30", 1),
    ("Event setup - Workshop room", "Sunday", "17:30", "18:00", 1),

    # Gophers helping at workshops and the signing / chill room.
    ("Event assistance - Workshop", "Saturday", "16:00", "18:00", 1),
    ("Event assistance - Workshop", "Sunday", "10:30", "12:30", 1),
    ("Signing / Chill room", "Saturday", "16:00", "18:00", 1),
    ("Signing / Chill room", "Sunday", "12:00", "14:00", 1),

    # Ticket check at the main stage all day (Saturday until the music night ends).
    ("Ticket check - Manestage", "Saturday", "09:30", "02:00", 1),
    ("Ticket check - Manestage", "Sunday", "09:30", "18:00", 1),
    ("Ticket check - Stairs", "Saturday", "09:30", "22:30", 1),
    ("Ticket check - Stairs", "Sunday", "09:30", "18:00", 1),
    ("Ticket check - Balcony", "Saturday", "19:30", "00:00", 1),

    # Driving guests: one driver almost all the time, two at the busy moments.
    ("Driving", "Friday", "16:00", "00:00", 1),
    ("Driving", "Saturday", "08:00", "03:00", 1),
    ("Driving", "Saturday", "08:00", "10:00", 2),
    ("Driving", "Sunday", "08:00", "21:00", 1),
    ("Driving", "Sunday", "08:00", "10:00", 2),
    ("Driving", "Sunday", "18:00", "20:00", 2),

    # Security: two posts all day, guests of honour guarded while they are around.
    ("Security - Downstairs", "Saturday", "09:30", "22:30", 1),
    ("Security - Downstairs", "Sunday", "09:30", "18:30", 1),
    ("Security - Upstairs", "Saturday", "09:30", "23:30", 1),
    ("Security - Upstairs", "Sunday", "09:30", "18:30", 1),
    ("GoH Security 1", "Saturday", "09:30", "18:30", 1),
    ("GoH Security 1", "Sunday", "09:30", "18:30", 1),
    ("GoH Security 2", "Saturday", "09:30", "10:00", 1),
    ("GoH Security 2", "Saturday", "12:30", "18:30", 1),
    ("GoH Security 2", "Sunday", "11:30", "18:30", 1),

    # Everyone: evening games on Saturday, teardown and cleanup on Sunday.
    ("Evening games", "Saturday", "18:30", "22:00", 5),
    ("Teardown", "Sunday", "15:30", "17:30", 3),
    ("Post-con cleanup", "Sunday", "20:00", "22:00", 5),
]

# The programme: (code, name, room, day, start, end, popularity). Popularity is how likely
# an event is to be wished for, relative to the others; 0 = not on the form, so nobody can
# wish for it and its "Name in form" stays empty. Saturday night is the music night on the
# main stage (Mane), one act per hour, the most wished-for part of the convention.
PROGRAMME = [
    ("FP1", "Friday panel 1", "Panel", "Friday", "20:00", "21:00", 0),
    ("FW1", "Friday workshop 1", "Workshop", "Friday", "20:30", "21:30", 0),
    ("FP2", "Friday panel 2", "Panel", "Friday", "21:30", "22:30", 0),
    ("FW2", "Friday workshop 2", "Workshop", "Friday", "22:00", "23:00", 0),

    ("OPN", "Opening ceremony", "Mane", "Saturday", "10:30", "12:00", 9),
    ("GQA", "Guest of honour Q&A", "Mane", "Saturday", "12:00", "13:00", 6),
    ("SP1", "Saturday panel 1", "Panel", "Saturday", "12:00", "13:00", 2),
    ("SW1", "Saturday workshop 1", "Workshop", "Saturday", "12:00", "14:00", 2),
    ("SM1", "Saturday stage show 1", "Mane", "Saturday", "13:30", "14:30", 5),
    ("SP2", "Saturday panel 2", "Panel", "Saturday", "13:30", "14:30", 0),
    ("SW2", "Saturday workshop 2", "Workshop", "Saturday", "14:00", "16:00", 2),
    ("SM2", "Saturday stage show 2", "Mane", "Saturday", "15:00", "16:00", 4),
    ("SP3", "Saturday panel 3", "Panel", "Saturday", "15:00", "16:00", 2),
    ("SW3", "Saturday workshop 3", "Workshop", "Saturday", "16:00", "18:00", 1),
    ("SP4", "Saturday panel 4", "Panel", "Saturday", "16:30", "17:30", 1),
    ("SP5", "Saturday evening panel", "Panel", "Saturday", "19:00", "20:30", 5),
    ("SW4", "Saturday evening activities", "Workshop", "Saturday", "19:00", "22:00", 6),
    ("ADV", "After-dark vendor hall", "Vendorhall", "Saturday", "19:00", "23:00", 3),
    ("MA1", "Music night, act 1", "Mane", "Saturday", "20:00", "21:00", 15),
    ("MA2", "Music night, act 2", "Mane", "Saturday", "21:00", "22:00", 9),
    ("MA3", "Music night, act 3", "Mane", "Saturday", "22:00", "23:00", 10),
    ("MA4", "Music night, act 4", "Mane", "Saturday", "23:00", "00:00", 10),
    ("MA5", "Music night, act 5", "Mane", "Saturday", "00:00", "01:00", 9),
    ("MA6", "Music night, act 6", "Mane", "Saturday", "01:00", "02:00", 5),

    ("UM1", "Sunday stage show 1", "Mane", "Sunday", "10:00", "11:30", 6),
    ("UP1", "Sunday panel 1", "Panel", "Sunday", "10:00", "11:30", 7),
    ("UW1", "Sunday workshop 1", "Workshop", "Sunday", "10:30", "12:30", 6),
    ("UM2", "Sunday stage show 2", "Mane", "Sunday", "11:30", "13:00", 8),
    ("UP2", "Sunday panel 2", "Panel", "Sunday", "11:30", "12:30", 3),
    ("UP3", "Sunday panel 3", "Panel", "Sunday", "12:30", "14:00", 0),
    ("UW2", "Sunday workshop 2", "Workshop", "Sunday", "12:30", "14:00", 1),
    ("UM3", "Sunday stage show 3", "Mane", "Sunday", "13:00", "14:00", 3),
    ("CHA", "Charity auction", "Mane", "Sunday", "14:00", "16:30", 5),
    ("CLS", "Closing ceremony", "Mane", "Sunday", "17:00", "18:00", 4),
]

# Wishes: how many volunteers have any, and how many REALLY / like-to-attend wishes each
# of them has (one is drawn from each list). The lists follow the real numbers, capped at
# the planned limits of 3 REALLY and 5 like-to-attend wishes per volunteer.
VOLUNTEERS_WITH_WISHES = 24
REALLY_WISHES = [0] * 5 + [1] * 5 + [2] * 5 + [3] * 9
LIKE_WISHES = [0] * 2 + [1] * 2 + [2] * 5 + [3] * 5 + [4] * 2 + [5] * 8


def make_demand() -> dict[tuple[str, int], int]:
    """CONVENTION as {(post, block): people needed}; a later line replaces an earlier one."""
    demand = {}
    for post, day, start, end, needed in CONVENTION:
        first_block = block_of(day, start, SETTINGS)
        block_after_last = block_of(day, end, SETTINGS)
        for block in range(first_block, block_after_last):
            demand[(post, block)] = needed
    return demand


def make_volunteers(rng: random.Random) -> list[dict]:
    """The volunteers, each a dict with nickname, team, skills, availability and wishes."""
    teams = []
    for team, _, count in TEAMS:
        teams += [team] * count
    teams += [""] * VOLUNTEERS_WITHOUT_TEAM

    volunteers = []
    for number, team in enumerate(teams, start=1):
        volunteers.append({"nickname": f"Volunteer {number:02}",
                           "team": team,
                           "skills": _skills(team, rng),
                           "availability": _availability(rng),
                           "wishes": {}})

    # A few volunteers outside the team can do some closed posts too.
    for post, (how_many, score) in EXTRA_QUALIFIED.items():
        group = _group_of(post)
        others = [volunteer for volunteer in volunteers if volunteer["team"] != group]
        for volunteer in rng.sample(others, k=how_many):
            volunteer["skills"][post] = score

    # Wishes for some of them.
    for volunteer in rng.sample(volunteers, k=VOLUNTEERS_WITH_WISHES):
        volunteer["wishes"] = _wishes(rng)
    return volunteers


def _skills(team: str, rng: random.Random) -> dict[str, int]:
    """One volunteer's skill scores: 3 for their team's own posts, 1 (sometimes 2) for every
    open post of another group, nothing for the closed posts of other teams."""
    skills = {}
    for post, group, _, open_to_everyone in POSTS:
        if group == team:
            skills[post] = 3
        elif open_to_everyone:
            skills[post] = 2 if rng.random() < CHANCE_OF_SCORE_2 else 1
    return skills


def _group_of(post: str) -> str:
    """The group of a post in POSTS."""
    for name, group, _, _ in POSTS:
        if name == post:
            return group
    raise ValueError(f"{post!r} is not in POSTS.")


def _availability(rng: random.Random) -> dict[str, str]:
    """One availability cell per day: nearly everyone is there all weekend; a rare volunteer
    misses Saturday, leaves Saturday evening, or misses Sunday."""
    availability = {"Friday": "yes", "Saturday": "yes", "Sunday": "yes"}
    roll = rng.random()
    if roll < 0.02:
        availability["Saturday"] = "no"
    elif roll < 0.04:
        availability["Saturday"] = "08:00-22:00"
    if rng.random() < 0.02:
        availability["Sunday"] = "no"
    return availability


def _wishes(rng: random.Random) -> dict[str, str]:
    """One volunteer's wishes: event code -> "Really" or "Like". The events are drawn by
    popularity, each at most once; events that are not on the form are never wished for."""
    really = rng.choice(REALLY_WISHES)
    like = rng.choice(LIKE_WISHES)
    candidates = {code: popularity for code, _, _, _, _, _, popularity in PROGRAMME
                  if popularity > 0}

    wishes = {}
    for level, count in [("Really", really), ("Like", like)]:
        for _ in range(count):
            codes = list(candidates)
            code = rng.choices(codes, weights=[candidates[code] for code in codes])[0]
            wishes[code] = level
            del candidates[code]  # each event at most once
    return wishes


def write_workbook(output: Path, volunteers: list[dict],
                   demand: dict[tuple[str, int], int]) -> None:
    """Fill a copy of the template with the teams, posts, volunteers, skills, events,
    demand and wishes."""
    workbook = openpyxl.load_workbook(TEMPLATE)
    workbook["ReadMe"]["A1"] = ("Large made-up example (generated by "
                                "tools/generate_large_example.py)")

    sheet = workbook["Teams"]
    for team, colour, _ in TEAMS:
        sheet.append([team, colour, None])

    sheet = workbook["Posts"]
    for post, group, colour, _ in POSTS:
        sheet.append([post, group, colour, None, None, None])

    sheet = workbook["Volunteers"]
    for volunteer in volunteers:
        availability = volunteer["availability"]
        sheet.append([volunteer["nickname"], volunteer["team"] or None, None,
                      availability["Friday"], availability["Saturday"],
                      availability["Sunday"], None, None, None])

    # Skills and Demand: one column per post after the first two.
    post_names = [post for post, _, _, _ in POSTS]
    for tab in ["Skills", "Demand"]:
        sheet = workbook[tab]
        for index, post in enumerate(post_names):
            sheet.cell(row=1, column=3 + index, value=post)

    sheet = workbook["Skills"]
    for row, volunteer in enumerate(volunteers, start=2):
        sheet.cell(row=row, column=1, value=volunteer["nickname"])
        sheet.cell(row=row, column=2, value=volunteer["team"] or None)
        for index, post in enumerate(post_names):
            sheet.cell(row=row, column=3 + index, value=volunteer["skills"].get(post))

    # Demand: one row per 15 minutes from the first to the last block with demand.
    sheet = workbook["Demand"]
    blocks = [block for _, block in demand]
    row = 2
    for block in range(min(blocks), max(blocks) + 1):
        day, time = day_and_time_of(block, SETTINGS)
        sheet.cell(row=row, column=1, value=day)
        sheet.cell(row=row, column=2, value=time)
        for index, post in enumerate(post_names):
            sheet.cell(row=row, column=3 + index, value=demand.get((post, block)))
        row += 1

    # Events: an event that is not on the form has no "Name in form".
    sheet = workbook["Events"]
    for code, name, room, day, start, end, popularity in PROGRAMME:
        name_in_form = name if popularity > 0 else None
        sheet.append([code, name_in_form, None, room, day, start, end])

    # Wishes: one row per wish, in columns A-C (the template's column D looks the event up).
    sheet = workbook["Wishes"]
    row = 2
    for volunteer in volunteers:
        for code, level in volunteer["wishes"].items():
            sheet.cell(row=row, column=1, value=volunteer["nickname"])
            sheet.cell(row=row, column=2, value=code)
            sheet.cell(row=row, column=3, value=level)
            row += 1

    workbook.save(output)


def main() -> None:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    rng = random.Random(SEED)
    demand = make_demand()
    volunteers = make_volunteers(rng)
    write_workbook(output, volunteers, demand)
    person_hours = sum(demand.values()) / 4
    wishes = sum(len(volunteer["wishes"]) for volunteer in volunteers)
    print(f"Written {output}: {len(volunteers)} volunteers, {len(POSTS)} posts, "
          f"{person_hours:.0f} person-hours of demand "
          f"({person_hours / len(volunteers):.1f} per volunteer), {len(PROGRAMME)} events, "
          f"{wishes} wishes.")


if __name__ == "__main__":
    main()
