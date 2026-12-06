"""Tests of the colours of posts and teams in the output (no workbook needed)."""
from scheduler.model import Post, Problem, Settings
from scheduler.writing.colours import PALETTE, fill, post_colours, team_colours


# Passed explicitly instead of relying on the defaults in model.py.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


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


# fill

def test_fill_of_a_colour_is_solid_in_that_colour():
    """A colour gives a solid fill in that colour (fgColor and bgColor, Excel needs both)."""
    # Arrange
    # (Nothing to arrange: the colour is the argument.)

    # Act
    result = fill("C9DAF8")

    # Assert
    assert result.fill_type == "solid"
    assert result.fgColor.rgb == "00C9DAF8"     # openpyxl puts "00" (alpha) in front
    assert result.bgColor.rgb == "00C9DAF8"


def test_fill_of_no_colour_is_no_fill():
    """An empty colour ("", no colour) gives no fill at all: the cell is white."""
    # Arrange
    # (Nothing to arrange: the colour is the argument.)

    # Act
    result = fill("")

    # Assert
    assert result.fill_type is None
