import pytest

from idea_board.render import render_template


def test_render_template_substitutes_values() -> None:
    template = "Hello {{name}}, today is {{day}}."
    rendered = render_template(template, {"name": "Alex", "day": "Monday"})
    assert rendered == "Hello Alex, today is Monday."


def test_render_template_raises_on_missing_variables() -> None:
    with pytest.raises(ValueError):
        render_template("{{a}} and {{b}}", {"a": "x"})
