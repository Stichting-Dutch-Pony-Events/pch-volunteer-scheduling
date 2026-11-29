"""Tests of the plain helpers of the Full overview tab (no workbook needed)."""
from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.writing.full_overview_sheet import (PALETTE, block_is_white, overview_days,
                                                   post_colours, shift_text,
                                                   split_at_day_boundaries, team_colours)


# Passed explicitly instead of relying on the defaults in model.py. Friday = blocks 0-95,
# Saturday = 96-191, Sunday = 192-287 (block 0 = Friday 06:00, block 32 = Friday 14:00).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


def _problem(demand: dict[tuple[str, int], int],
             volunteers: list[Volunteer] | None = None) -> Problem:
    """A problem with this demand at Tickets and Infobooth, and these volunteers (or none)."""
    if volunteers is None:
        volunteers = []
    return Problem(volunteers=volunteers,
                   posts=[Post("Tickets"), Post("Infobooth")],
                   demand=demand,
                   settings=RULES)


# overview_days

def test_day_starts_at_the_whole_hour_before_its_first_demand():
    """A day whose demand starts on :15 gets columns from the whole hour before it."""
    # Arrange
    # Tickets Friday 14:15-15:00 (blocks 33-35).
    demand = {}
    for block in range(33, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(demand)

    # Act
    result = overview_days(problem)

    # Assert
    # Friday's first block is 32 (14:00), the whole hour before 14:15.
    assert result[0][1][0] == 32


def test_day_ends_at_the_end_of_the_hour_of_its_last_demand():
    """A day whose demand ends on :15 gets columns up to the end of that hour."""
    # Arrange
    # Tickets Friday 14:00-15:15 (blocks 32-36): the last demand is the quarter 15:00-15:15.
    demand = {}
    for block in range(32, 37):
        demand[("Tickets", block)] = 1
    problem = _problem(demand)

    # Act
    result = overview_days(problem)

    # Assert
    # Friday's last block is 39 (15:45), the last quarter of the hour 15:00-16:00.
    assert result[0][1][-1] == 39


def test_demand_on_whole_hours_keeps_exactly_its_blocks():
    """Demand from a whole hour to a whole hour gives exactly those blocks."""
    # Arrange
    # Tickets Friday 14:00-16:00 (blocks 32-39).
    demand = {}
    for block in range(32, 40):
        demand[("Tickets", block)] = 1
    problem = _problem(demand)

    expected = [("Friday", list(range(32, 40)))]

    # Act
    result = overview_days(problem)

    # Assert
    assert result == expected


def test_gaps_in_a_days_demand_keep_their_columns():
    """The blocks between two pieces of demand on one day are kept."""
    # Arrange
    # Tickets Friday 10:00-11:00 (blocks 16-19) and 14:00-15:00 (blocks 32-35).
    demand = {}
    for block in [*range(16, 20), *range(32, 36)]:   # * unpacks both ranges into one list
        demand[("Tickets", block)] = 1
    problem = _problem(demand)

    expected = [("Friday", list(range(16, 36)))]

    # Act
    result = overview_days(problem)

    # Assert
    assert result == expected


def test_each_day_with_demand_gets_its_own_entry_in_day_order():
    """Every day with demand is an entry of its own, in day order; a day without is left out."""
    # Arrange
    # Sunday 10:00-11:00 (blocks 208-211) and Friday 14:00-15:00 (blocks 32-35); Saturday has
    # no demand. Sunday goes into the demand first, so the order must come from the days.
    demand = {}
    for block in range(208, 212):
        demand[("Infobooth", block)] = 1
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(demand)

    expected = [("Friday", list(range(32, 36))), ("Sunday", list(range(208, 212)))]

    # Act
    result = overview_days(problem)

    # Assert
    assert result == expected


def test_night_demand_belongs_to_its_convention_day():
    """Demand after midnight is part of the convention day before it."""
    # Arrange
    # Tickets Saturday 23:00 to Saturday 01:00 (blocks 164-171, the night after Saturday).
    demand = {}
    for block in range(164, 172):
        demand[("Tickets", block)] = 1
    problem = _problem(demand)

    expected = [("Saturday", list(range(164, 172)))]

    # Act
    result = overview_days(problem)

    # Assert
    assert result == expected


def test_no_demand_gives_no_days():
    """Without any demand there are no days to show."""
    # Arrange
    problem = _problem({})

    # Act
    result = overview_days(problem)

    # Assert
    assert result == []


# shift_text

def test_shift_text_has_the_post_and_the_times_on_two_lines():
    """The text is the post, a newline, then the start and end time."""
    # Arrange
    # (Nothing to arrange: Tickets Friday 14:00-16:00 = blocks 32 up to 40.)

    # Act
    result = shift_text("Tickets", 32, 40, RULES)

    # Assert
    assert result == "Tickets\n14:00-16:00"


def test_shift_until_the_end_of_the_convention_ends_at_06_00():
    """A shift that runs to the very end of the last day ends at 06:00."""
    # Arrange
    # (Nothing to arrange: Sunday night 05:00-06:00 = blocks 284 up to 288; the block after
    # the last one is outside the convention.)

    # Act
    result = shift_text("Tickets", 284, 288, RULES)

    # Assert
    assert result == "Tickets\n05:00-06:00"


# block_is_white

def test_free_block_is_white_when_available_and_the_convention_is_on():
    """Available and some post has demand at that block: white."""
    # Arrange
    volunteer = Volunteer(name="Mock Mane", skills={"Tickets": 1},
                          available_blocks=all_blocks(RULES))
    problem = _problem({("Tickets", 32): 1}, volunteers=[volunteer])

    # Act
    result = block_is_white(volunteer, 32, problem)

    # Assert
    assert result is True


def test_free_block_is_grey_when_not_available():
    """Not available at that block: grey, even with demand."""
    # Arrange
    # Mock Mane is only there on Saturday (blocks 96-191); the demand is on Friday.
    volunteer = Volunteer(name="Mock Mane", skills={"Tickets": 1},
                          available_blocks=set(range(96, 192)))
    problem = _problem({("Tickets", 32): 1}, volunteers=[volunteer])

    # Act
    result = block_is_white(volunteer, 32, problem)

    # Assert
    assert result is False


def test_free_block_is_grey_without_demand():
    """No post has demand at that block: grey, even when available."""
    # Arrange
    volunteer = Volunteer(name="Mock Mane", skills={"Tickets": 1},
                          available_blocks=all_blocks(RULES))
    problem = _problem({("Tickets", 32): 1}, volunteers=[volunteer])

    # Act
    result = block_is_white(volunteer, 33, problem)

    # Assert
    assert result is False


def test_demand_at_a_post_the_volunteer_cannot_do_still_counts():
    """Demand at any post counts, also one the volunteer is not qualified for."""
    # Arrange
    # Mock Mane can only do Tickets; the only demand is at Infobooth.
    volunteer = Volunteer(name="Mock Mane", skills={"Tickets": 1},
                          available_blocks=all_blocks(RULES))
    problem = _problem({("Infobooth", 32): 1}, volunteers=[volunteer])

    # Act
    result = block_is_white(volunteer, 32, problem)

    # Assert
    assert result is True


# split_at_day_boundaries

def test_shift_within_one_day_is_one_piece():
    """A shift that does not cross 06:00 stays as it is."""
    # Arrange
    # (Nothing to arrange: Friday 14:00-16:00 = blocks 32 up to 40.)

    # Act
    result = split_at_day_boundaries(32, 40)

    # Assert
    assert result == [(32, 40)]


def test_shift_across_the_day_boundary_becomes_two_pieces():
    """A shift across 06:00 is split there: one piece per convention day."""
    # Arrange
    # (Nothing to arrange: Friday night 05:00 to Saturday 07:00 = blocks 92 up to 100; block
    # 96 is Saturday 06:00, the start of the next convention day.)

    # Act
    result = split_at_day_boundaries(92, 100)

    # Assert
    assert result == [(92, 96), (96, 100)]


def test_shift_ending_exactly_at_06_00_is_one_piece():
    """A shift that ends at 06:00 stays in its own day (06:00 is only its end)."""
    # Arrange
    # (Nothing to arrange: Friday night 05:00-06:00 = blocks 92 up to 96.)

    # Act
    result = split_at_day_boundaries(92, 96)

    # Assert
    assert result == [(92, 96)]


def test_post_name_is_broken_after_its_first_dash():
    """A post named "post - detail" is written as post and detail on two lines."""
    # Arrange
    # (Nothing to arrange: Friday 14:00-16:00 = blocks 32 up to 40.)

    # Act
    result = shift_text("Autographs & Photographs - Selling table", 32, 40, RULES)

    # Assert
    assert result == "Autographs & Photographs\nSelling table\n14:00-16:00"


def test_only_the_first_dash_is_broken():
    """Only the first " - " of a post name becomes a new line."""
    # Arrange
    # (Nothing to arrange: Friday 14:00-16:00 = blocks 32 up to 40.)

    # Act
    result = shift_text("Ticket check - Stairs - Balcony", 32, 40, RULES)

    # Assert
    assert result == "Ticket check\nStairs - Balcony\n14:00-16:00"


# post_colours

def _problem_with_posts(posts: list[Post]) -> Problem:
    """A problem with only these posts (no volunteers, no demand): enough for the colours."""
    return Problem(volunteers=[], posts=posts, demand={}, settings=RULES)


def test_post_with_a_colour_keeps_it():
    """A post with its own colour keeps that colour."""
    # Arrange
    problem = _problem_with_posts([Post(name="Tickets", group="Ticketing", colour="C9DAF8")])

    # Act
    result = post_colours(problem)

    # Assert
    assert result == {"Tickets": "C9DAF8"}


def test_post_without_a_colour_gets_the_first_palette_colour():
    """The first post without a colour gets the first colour of the palette."""
    # Arrange
    problem = _problem_with_posts([Post(name="Tickets", group="Ticketing")])

    # Act
    result = post_colours(problem)

    # Assert
    assert result == {"Tickets": PALETTE[0]}


def test_posts_of_one_group_without_a_colour_share_a_palette_colour():
    """Posts of the same group without a colour get the same palette colour."""
    # Arrange
    problem = _problem_with_posts([Post(name="Tickets", group="Ticketing"),
                                   Post(name="Badge check", group="Ticketing")])

    # Act
    result = post_colours(problem)

    # Assert
    assert result == {"Tickets": PALETTE[0], "Badge check": PALETTE[0]}


def test_groups_get_palette_colours_in_the_order_of_the_posts():
    """Each group without a colour gets the next palette colour; coloured posts skip none."""
    # Arrange
    # Infobooth has its own colour, so it does not use up a palette colour: Security gets
    # the second one.
    problem = _problem_with_posts([Post(name="Tickets", group="Ticketing"),
                                   Post(name="Infobooth", group="Infobooth", colour="D9EAD3"),
                                   Post(name="Security", group="Security")])

    expected = {"Tickets": PALETTE[0], "Infobooth": "D9EAD3", "Security": PALETTE[1]}

    # Act
    result = post_colours(problem)

    # Assert
    assert result == expected


def test_post_without_a_group_or_colour_gets_a_palette_colour_of_its_own():
    """A post without a group is a group of its own for the palette."""
    # Arrange
    problem = _problem_with_posts([Post(name="Tickets"), Post(name="Infobooth")])

    # Act
    result = post_colours(problem)

    # Assert
    assert result == {"Tickets": PALETTE[0], "Infobooth": PALETTE[1]}


def test_palette_starts_again_after_its_last_colour():
    """After the last palette colour the next group gets the first colour again."""
    # Arrange
    # One post more than there are palette colours, each its own group: "Post 0", "Post 1",
    # ...; the last one comes after the end of the palette.
    posts = []
    for number in range(0, len(PALETTE) + 1):
        posts.append(Post(name=f"Post {number}"))
    problem = _problem_with_posts(posts)

    # Act
    result = post_colours(problem)

    # Assert
    assert result[f"Post {len(PALETTE)}"] == PALETTE[0]


# team_colours

def test_team_with_a_colour_keeps_it():
    """A team with its own colour keeps that colour."""
    # Arrange
    problem = Problem(volunteers=[], posts=[], demand={}, settings=RULES,
                      team_colours={"Ticketing": "C9DAF8"})

    # Act
    result = team_colours(problem)

    # Assert
    assert result == {"Ticketing": "C9DAF8"}


def test_teams_without_a_colour_get_palette_colours_in_turn():
    """Teams without a colour get the palette colours in the order of the Teams tab."""
    # Arrange
    problem = Problem(volunteers=[], posts=[], demand={}, settings=RULES,
                      team_colours={"Gopher": "", "Ticketing": "C9DAF8", "Tech": ""})

    expected = {"Gopher": PALETTE[0], "Ticketing": "C9DAF8", "Tech": PALETTE[1]}

    # Act
    result = team_colours(problem)

    # Assert
    assert result == expected
