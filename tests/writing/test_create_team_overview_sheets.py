"""Tests of create_team_overview_sheets and team_tab_name: one overview tab per team."""
import pytest


# team_tab_name

def test_tab_name_is_team_and_the_team_name():
    """A team's tab is called "Team " plus the team name."""
    # Idea: team_tab_name("Tech") == "Team Tech".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_long_tab_name_is_cut_to_31_characters():
    """Excel allows at most 31 characters in a tab name, so a longer one is cut."""
    # Idea: a team name of 40 "x" -> "Team " + 26 "x" (31 characters).
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_characters_excel_forbids_become_a_dash():
    """Each of [ ] : * ? / and backslash in a team name becomes "-" in the tab name."""
    # Idea: "Ops/Stewards [1]: a*b?c\\d" -> "Team Ops-Stewards -1-- a-b-c-d".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# create_team_overview_sheets

def test_each_team_with_volunteers_gets_a_tab_in_the_order_of_the_teams_tab():
    """One tab per team, in the order of problem.team_colours."""
    # Idea: team_colours {"Tech": "", "Ticketing": ""}, Mock Mane Ticketing, Testy Hooves
    # Tech -> sheetnames end with ["Team Tech", "Team Ticketing"].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_team_tab_lists_only_that_teams_volunteers():
    """A team tab has a row for each volunteer of that team, and no one else."""
    # Idea: Mock Mane and Dummy Dash in Ticketing, Testy Hooves in Tech -> column A of
    # "Team Ticketing" from row 3: "Dummy Dash\n(Ticketing)", "Mock Mane\n(Ticketing)", then
    # nothing.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_team_without_volunteers_gets_no_tab():
    """A team on the Teams tab that nobody is in gets no tab."""
    # Idea: team_colours {"Tech": "", "Gopher": ""}, only Tech has a volunteer -> no
    # "Team Gopher".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_volunteers_without_a_team_get_no_tab():
    """Without any teams no team tab is added."""
    # Idea: Mock Mane without a team -> the workbook's sheetnames are unchanged.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_team_tab_has_the_same_columns_as_the_full_overview():
    """The time row of a team tab equals the time row of the Full overview."""
    # Idea: demand on Friday and Saturday, only Testy Hooves (Tech) works on Saturday ->
    # row 2 of "Team Tech" == row 2 of "Full overview" (both days, also the separator).
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_existing_team_tab_raises_value_error():
    """A team tab name that is already in the workbook is refused."""
    # Idea: call create_team_overview_sheets twice; the second raises ValueError naming
    # "Team Ticketing".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
