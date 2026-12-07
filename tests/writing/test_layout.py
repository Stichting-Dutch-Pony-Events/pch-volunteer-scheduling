"""Tests of the layout helpers shared by the output tabs (no workbook needed)."""
import pytest

from scheduler.writing.layout import column_width


# Column widths for column_width (it has no defaults; concrete numbers here, not the
# constants of a sheet).
MIN_WIDTH = 12
MAX_WIDTH = 25
PADDING = 2


# column_width: the width of a column from the texts in it. Every call passes
# minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING (12, 25, 2) explicitly.

def test_column_is_as_wide_as_its_longest_text_plus_padding():
    """The longest text "Event setup - Panel" (19 characters) gives a width of 21."""
    # Arrange
    texts = ["Mock Mane", "Event setup - Panel", "08:00-10:00"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 21


def test_column_is_never_narrower_than_the_minimum():
    """Only a short text ("Pip") still gives the minimum width of 12."""
    # Arrange
    texts = ["Pip"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 12


def test_column_is_never_wider_than_the_maximum():
    """A text of 40 characters gives the maximum width of 25."""
    # Arrange
    texts = ["Event setup - Workshop room and balcony"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 25


def test_column_without_any_text_gets_the_minimum():
    """No texts at all (an empty list) give the minimum width of 12."""
    # Arrange
    texts = []

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 12


# column_width with other values than the usual 12, 25 and 2: each test changes one of them
# and passes the other two as usual (MIN_WIDTH, MAX_WIDTH, PADDING). These catch a
# column_width that ignores its parameters and uses the sheet's constants itself.

def test_column_width_uses_the_given_padding():
    """With padding 4 the longest text "Event setup - Panel" (19) gives a width of 23."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=4)

    # Assert
    assert width == 23


def test_column_width_uses_the_given_minimum():
    """With minimum 15 a short text ("Pip") gives a width of 15."""
    # Arrange
    texts = ["Pip"]

    # Act
    width = column_width(texts=texts, minimum=15, maximum=MAX_WIDTH, padding=PADDING)

    # Assert
    assert width == 15


def test_column_width_uses_the_given_maximum():
    """With maximum 20 the text "Event setup - Panel" (19 + 2 = 21) gives a width of 20."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=20, padding=PADDING)

    # Assert
    assert width == 20


# column_width with invalid widths: a ValueError, so a mistake in a sheet's constants shows
# up at once instead of as a strange column.

@pytest.mark.parametrize("minimum, maximum, padding, match", [
    (-1, 25, 2, r"minimum \(-1\)"),    # negative minimum
    (12, -1, 2, r"maximum \(-1\)"),    # negative maximum
    (12, 25, -1, r"padding \(-1\)"),   # negative padding
])
def test_column_width_with_a_negative_width_raises_value_error(minimum: int, maximum: int,
                                                               padding: int, match: str):
    """A negative minimum, maximum or padding raises ValueError."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(ValueError, match=match):
        column_width(texts=texts, minimum=minimum, maximum=maximum, padding=padding)


def test_column_width_with_a_maximum_below_the_minimum_raises_value_error():
    """A maximum of 10 with a minimum of 12 raises ValueError."""
    # Arrange
    texts = ["Event setup - Panel"]

    # Act
    # (Act and Assert on the same line)

    # Assert
    with pytest.raises(ValueError, match="maximum.*minimum"):
        column_width(texts=texts, minimum=12, maximum=10, padding=PADDING)


def test_column_width_with_padding_above_the_maximum_gives_the_maximum():
    """Padding 30 with a maximum of 25 is no error: the width is the maximum, 25."""
    # Arrange
    texts = ["Pip"]

    # Act
    width = column_width(texts=texts, minimum=MIN_WIDTH, maximum=MAX_WIDTH, padding=30)

    # Assert
    assert width == 25
