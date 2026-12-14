"""Generate a made-up input workbook at about the scale of PonyCon Holland.

Not part of the scheduler and not a test: a tool to make tests/data/large_input.xlsx, a
workbook big enough to time the solver on (about 45 volunteers, 25 posts, three days).
Everything in it is made up: volunteers are "Volunteer 01" to "Volunteer 45".

The posts and their demand are written out by hand below (CONVENTION); the volunteers
(team, skills, availability) are drawn at random with a fixed seed, so running this again
gives exactly the same workbook. Change SEED for another set of volunteers.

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
NUMBER_OF_VOLUNTEERS = 45

# Teams: (name, colour, how many volunteers). Together NUMBER_OF_VOLUNTEERS.
TEAMS = [("Ticketing", "C9DAF8", 8),
         ("Infobooth", "D9EAD3", 6),
         ("Security", "F4CCCC", 10),
         ("Gopher", "FFF2CC", 15),
         ("Events", "EAD1DC", 4),
         ("Drivers", "D9D2E9", 2)]

# Posts: (post, group, colour). The group is the team whose members do it as their main
# role (skill score 3), "" for specific tasks anyone may be trained for.
POSTS = [("Tickets", "Ticketing", "C9DAF8"),
         ("Infobooth", "Infobooth", "D9EAD3"),
         ("Security - Entrance", "Security", "F4CCCC"),
         ("Security - Hall", "Security", "F4CCCC"),
         ("Security - Upstairs", "Security", "F4CCCC"),
         ("GoH Security 1", "Security", "E06666"),
         ("GoH Security 2", "Security", "E06666"),
         ("Ticket check - Manestage", "Gopher", "FFF2CC"),
         ("Ticket check - Stairs", "Gopher", "FFF2CC"),
         ("Vendorguarding", "Gopher", "FCE5CD"),
         ("AD Vendorhall guarding", "Gopher", "FCE5CD"),
         ("Event setup - Panel", "Events", "EAD1DC"),
         ("Event setup - Workshop", "Events", "EAD1DC"),
         ("Event assistance", "Events", "EAD1DC"),
         ("Question vetting", "Events", "EAD1DC"),
         ("Manestage clean", "Gopher", "FFF2CC"),
         ("Signing session", "Events", "EAD1DC"),
         ("Cosplay backstage", "Events", "EAD1DC"),
         ("Charity auction runner", "Events", "EAD1DC"),
         ("Evening games", "Events", "EAD1DC"),
         ("Music ticket check", "Gopher", "FFF2CC"),
         ("Driving", "Drivers", "D9D2E9"),
         ("Setup", "", "CFE2F3"),
         ("Cleanup", "", "CFE2F3")]

# The demand: (post, day, start, end, people needed). End is not included; times after
# midnight belong to the day before (Saturday "22:00", "02:00" = Saturday night). A later
# line for the same post and time replaces an earlier one, so a long line can be followed
# by a busier or quieter piece.
CONVENTION = [
    # Setup on Friday before the doors open, cleanup on Sunday after they close.
    ("Setup", "Friday", "10:00", "13:00", 6),
    ("Cleanup", "Sunday", "17:30", "20:00", 6),

    # Tickets: 5 people at the opening rush, then fewer.
    ("Tickets", "Friday", "13:00", "21:00", 2),
    ("Tickets", "Friday", "13:00", "15:00", 5),
    ("Tickets", "Friday", "15:00", "17:00", 3),
    ("Tickets", "Saturday", "08:30", "18:00", 2),
    ("Tickets", "Saturday", "08:30", "11:00", 4),
    ("Tickets", "Saturday", "12:30", "13:00", 3),
    ("Tickets", "Sunday", "09:00", "15:00", 1),
    ("Tickets", "Sunday", "09:00", "11:00", 2),

    # Infobooth: most of the day.
    ("Infobooth", "Friday", "13:00", "22:00", 2),
    ("Infobooth", "Saturday", "09:00", "22:00", 2),
    ("Infobooth", "Saturday", "19:00", "22:00", 1),
    ("Infobooth", "Sunday", "09:00", "17:30", 2),
    ("Infobooth", "Saturday", "10:00", "10:30", 3),

    # Security: three posts most of the day, Saturday evening down to one (the entrance,
    # until the music night ends).
    ("Security - Entrance", "Friday", "13:00", "00:00", 1),
    ("Security - Hall", "Friday", "13:00", "23:00", 1),
    ("Security - Upstairs", "Friday", "14:00", "22:00", 1),
    ("Security - Entrance", "Saturday", "09:00", "03:00", 1),
    ("Security - Hall", "Saturday", "09:00", "21:00", 1),
    ("Security - Upstairs", "Saturday", "09:30", "20:00", 1),
    ("Security - Entrance", "Sunday", "09:00", "18:00", 1),
    ("Security - Hall", "Sunday", "09:00", "17:30", 1),
    ("Security - Upstairs", "Sunday", "09:30", "17:00", 1),

    # Guest of honour security: during their panels and signing sessions.
    ("GoH Security 1", "Friday", "16:00", "17:30", 1),
    ("GoH Security 1", "Saturday", "11:00", "12:30", 1),
    ("GoH Security 2", "Saturday", "11:00", "12:30", 1),
    ("GoH Security 1", "Saturday", "14:30", "16:30", 1),
    ("GoH Security 2", "Saturday", "14:30", "16:30", 1),
    ("GoH Security 1", "Sunday", "12:00", "14:30", 1),
    ("GoH Security 2", "Sunday", "13:00", "14:30", 1),

    # Gophers in the main part of the day: ticket check (about 2) and vendor guarding
    # (about 3).
    ("Ticket check - Manestage", "Friday", "15:30", "18:00", 1),
    ("Ticket check - Manestage", "Saturday", "10:00", "18:00", 1),
    ("Ticket check - Stairs", "Saturday", "10:00", "18:00", 1),
    ("Ticket check - Manestage", "Sunday", "10:00", "17:00", 1),
    ("Ticket check - Stairs", "Sunday", "10:30", "16:00", 1),
    ("Vendorguarding", "Friday", "14:00", "18:00", 1),
    ("Vendorguarding", "Saturday", "10:00", "18:00", 2),
    ("AD Vendorhall guarding", "Saturday", "10:00", "18:00", 1),
    ("Vendorguarding", "Sunday", "10:00", "17:00", 2),
    ("AD Vendorhall guarding", "Sunday", "10:00", "16:00", 1),

    # Events: setting up rooms before a panel or workshop (short pieces), helping during
    # workshops, vetting questions before a panel, cleaning the main stage after a show.
    ("Event setup - Panel", "Friday", "15:30", "16:00", 1),
    ("Event setup - Panel", "Saturday", "09:30", "10:00", 1),
    ("Event setup - Panel", "Saturday", "12:30", "13:00", 1),
    ("Event setup - Panel", "Saturday", "15:00", "15:30", 1),
    ("Event setup - Panel", "Sunday", "10:00", "10:30", 1),
    ("Event setup - Panel", "Sunday", "13:30", "14:00", 1),
    ("Event setup - Workshop", "Saturday", "10:00", "10:30", 1),
    ("Event setup - Workshop", "Saturday", "13:30", "14:00", 1),
    ("Event setup - Workshop", "Sunday", "11:00", "11:30", 1),
    ("Event setup - Workshop", "Saturday", "16:30", "17:00", 1),
    ("Event setup - Workshop", "Sunday", "14:30", "15:00", 1),
    ("Event setup - Panel", "Saturday", "17:00", "17:30", 1),
    ("Event setup - Panel", "Friday", "19:30", "20:00", 1),
    ("Event assistance", "Saturday", "10:30", "12:00", 1),
    ("Event assistance", "Saturday", "14:00", "16:00", 1),
    ("Event assistance", "Sunday", "11:30", "13:00", 1),
    ("Question vetting", "Friday", "16:00", "17:00", 1),
    ("Question vetting", "Saturday", "11:00", "12:00", 1),
    ("Question vetting", "Sunday", "12:00", "13:00", 1),
    ("Manestage clean", "Friday", "18:00", "18:30", 2),
    ("Manestage clean", "Saturday", "13:00", "13:30", 2),
    ("Manestage clean", "Saturday", "18:30", "19:00", 2),
    ("Manestage clean", "Sunday", "15:00", "15:30", 2),
    ("Signing session", "Saturday", "14:30", "16:30", 2),
    ("Signing session", "Sunday", "13:00", "14:30", 2),
    ("Cosplay backstage", "Saturday", "16:00", "18:30", 2),
    ("Charity auction runner", "Sunday", "14:30", "16:30", 2),
    ("Evening games", "Friday", "20:00", "23:00", 1),
    ("Evening games", "Saturday", "19:30", "22:30", 2),
    ("Music ticket check", "Saturday", "22:00", "02:00", 1),

    # Driving guests between the station / hotel and the venue.
    ("Driving", "Friday", "10:00", "12:00", 1),
    ("Driving", "Saturday", "08:00", "09:00", 1),
    ("Driving", "Saturday", "23:00", "00:00", 1),
    ("Driving", "Sunday", "18:00", "20:00", 1),
]

# Posts a member of each team may be trained for besides their own (score 1 or 2).
EXTRA_POSTS = {
    "Ticketing": ["Infobooth", "Ticket check - Manestage", "Ticket check - Stairs",
                  "Vendorguarding", "Music ticket check", "Charity auction runner"],
    "Infobooth": ["Tickets", "Ticket check - Manestage", "Signing session",
                  "Question vetting", "Evening games"],
    "Security": ["Ticket check - Manestage", "Ticket check - Stairs", "Vendorguarding",
                 "AD Vendorhall guarding", "Music ticket check", "Driving"],
    "Gopher": ["Tickets", "Infobooth", "Event setup - Panel", "Event setup - Workshop",
               "Event assistance", "Cosplay backstage", "Evening games",
               "Charity auction runner", "Signing session"],
    "Events": ["Infobooth", "Manestage clean", "Ticket check - Manestage",
               "Vendorguarding"],
    "Drivers": ["Infobooth", "Vendorguarding", "AD Vendorhall guarding", "Tickets"],
}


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
    """The volunteers, each a dict with nickname, team, skills, availability and limits."""
    teams = []
    for team, _, count in TEAMS:
        teams += [team] * count
    assert len(teams) == NUMBER_OF_VOLUNTEERS

    volunteers = []
    for number, team in enumerate(teams, start=1):
        skills = {}
        # Their team's own posts: main role (3), sometimes only "good at it" (2).
        for post, group, _ in POSTS:
            if group == team:
                skills[post] = 3 if rng.random() < 0.8 else 2
        # A few posts of other teams, at score 1 or 2.
        for post in rng.sample(EXTRA_POSTS[team], k=rng.randint(2, 4)):
            skills[post] = rng.choice([1, 1, 2])
        # Setup and cleanup: almost everyone can help.
        if rng.random() < 0.85:
            skills["Setup"] = 1
        if rng.random() < 0.85:
            skills["Cleanup"] = 1

        volunteers.append({"nickname": f"Volunteer {number:02}",
                           "team": team,
                           "skills": skills,
                           "availability": _availability(rng),
                           "max_per_day": 6 if rng.random() < 0.1 else None})
    return volunteers


def _availability(rng: random.Random) -> dict[str, str]:
    """One availability cell per day: most are there all weekend, some arrive late or
    leave early."""
    availability = {"Friday": "yes", "Saturday": "yes", "Sunday": "yes"}
    roll = rng.random()
    if roll < 0.20:
        availability["Friday"] = "no"
    elif roll < 0.45:
        availability["Friday"] = rng.choice(["14:00-06:00", "16:00-06:00", "18:00-06:00"])
    roll = rng.random()
    if roll < 0.08:
        availability["Sunday"] = "no"
    elif roll < 0.30:
        availability["Sunday"] = rng.choice(["08:00-14:00", "08:00-16:00"])
    if rng.random() < 0.08:
        availability["Saturday"] = rng.choice(["08:00-20:00", "12:00-06:00"])
    return availability


def write_workbook(output: Path, volunteers: list[dict],
                   demand: dict[tuple[str, int], int]) -> None:
    """Fill a copy of the template with the teams, posts, volunteers, skills and demand."""
    workbook = openpyxl.load_workbook(TEMPLATE)
    workbook["ReadMe"]["A1"] = ("Large made-up example (generated by "
                                "tools/generate_large_example.py)")

    sheet = workbook["Teams"]
    for team, colour, _ in TEAMS:
        sheet.append([team, colour, None])

    sheet = workbook["Posts"]
    for post, group, colour in POSTS:
        sheet.append([post, group, colour, None, None, None])

    sheet = workbook["Volunteers"]
    for volunteer in volunteers:
        availability = volunteer["availability"]
        sheet.append([volunteer["nickname"], volunteer["team"], None,
                      availability["Friday"], availability["Saturday"],
                      availability["Sunday"], volunteer["max_per_day"], None, None])

    # Skills and Demand: one column per post after the first two, header styled like the
    # template's own (rotated) post headers.
    post_names = [post for post, _, _ in POSTS]
    for tab in ["Skills", "Demand"]:
        sheet = workbook[tab]
        for index, post in enumerate(post_names):
            sheet.cell(row=1, column=3 + index, value=post)

    sheet = workbook["Skills"]
    for row, volunteer in enumerate(volunteers, start=2):
        sheet.cell(row=row, column=1, value=volunteer["nickname"])
        sheet.cell(row=row, column=2, value=volunteer["team"])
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

    workbook.save(output)


def main() -> None:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    rng = random.Random(SEED)
    demand = make_demand()
    volunteers = make_volunteers(rng)
    write_workbook(output, volunteers, demand)
    person_hours = sum(demand.values()) / 4
    print(f"Written {output}: {len(volunteers)} volunteers, {len(POSTS)} posts, "
          f"{person_hours:.0f} person-hours of demand "
          f"({person_hours / len(volunteers):.1f} per volunteer).")


if __name__ == "__main__":
    main()
