"""The colours of posts and teams in the output, shared by the output tabs.

A post or team with its own colour (from the Posts or Teams tab) keeps it; one without
gets a colour from PALETTE, so every tab shows the same colour for the same post or team.
fill turns such a colour into the fill of a cell.
"""
from openpyxl.styles import PatternFill

from scheduler.model import Post, Problem

# Borrowed from UKPC: the task colours of its Full Overview, given in turn to the post
# groups and teams that have no colour of their own (see post_colours, team_colours).
PALETTE = ["B4A7D6", "EA9999", "A4C2F4", "B6D7A8", "D0E0E3", "D5A6BD", "FBE69C", "A2C4C9",
           "F9CB9C"]

# Light orange in the Day and Time cells of a row in a meal window (see is_meal_time).
MEAL_COLOUR = "FCE4D6"


def post_colours(problem: Problem) -> dict[str, str]:
    """The colour of every post in the output: its own colour, else one from PALETTE.

    A post without a colour gets the palette colour of its group, so a group's posts look
    alike; a post without a group counts as a group of its own. The groups that need a
    colour get the palette colours in the order of the Posts tab, starting again at the
    first colour after the last one.
    """
    # 1. The groups that need a palette colour, in the order of the Posts tab. A post without
    #    a group stands for itself (its name is its "group").
    groups_without_colour = []
    for post in problem.posts:
        group = _colour_group(post)
        if post.colour == "" and group not in groups_without_colour:
            groups_without_colour.append(group)

    # 2. Every post: its own colour, or the palette colour of its group. The % starts again
    #    at the first palette colour after the last one.
    colours = {}
    for post in problem.posts:
        if post.colour != "":
            colours[post.name] = post.colour
        else:
            index = groups_without_colour.index(_colour_group(post))
            colours[post.name] = PALETTE[index % len(PALETTE)]
    return colours


def team_colours(problem: Problem) -> dict[str, str]:
    """The colour of every team in the output: its own colour, else one from PALETTE.

    The teams are those of problem.team_colours (in that order); the teams without a colour
    get the palette colours in turn, starting again after the last one.
    """
    colours = {}
    teams_given_a_palette_colour = 0
    for team, colour in problem.team_colours.items():
        if colour != "":
            colours[team] = colour
        else:
            colours[team] = PALETTE[teams_given_a_palette_colour % len(PALETTE)]
            teams_given_a_palette_colour = teams_given_a_palette_colour + 1
    return colours


def fill(colour: str) -> PatternFill:
    """A solid fill in this colour ("RRGGBB"), or no fill at all (white) for "" (no colour).

    "No fill" is a fill too, so setting it also removes a grey that was there before.
    """
    if colour == "":
        return PatternFill(fill_type=None)
    # bgColor as well as fgColor: Excel needs both for some fills (see CLAUDE.md).
    return PatternFill(fill_type="solid", fgColor=colour, bgColor=colour)


def _colour_group(post: Post) -> str:
    """The group a post shares its palette colour with: its group, or its own name."""
    if post.group == "":
        return post.name
    return post.group
