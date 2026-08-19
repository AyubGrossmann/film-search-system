"""Дополнительные тесты ввода и форматирования."""

import formatter
from validation import get_int, get_non_empty_text, get_year_range_input


def test_get_int_rejects_invalid_and_out_of_range(monkeypatch, capsys):
    answers = iter(["abc", "0", "5"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert get_int("Число: ", 1, 10) == 5
    output = capsys.readouterr().out
    assert "целое число" in output
    assert "меньше 1" in output


def test_get_non_empty_text_rejects_empty(monkeypatch, capsys):
    answers = iter(["   ", " Matrix "])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert get_non_empty_text("Поиск: ") == "Matrix"
    assert "не может быть пустым" in capsys.readouterr().out


def test_year_range_rejects_reverse_range(monkeypatch, capsys):
    answers = iter(["2012", "2005", "2005", "2012"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert get_year_range_input(2000, 2020) == (2005, 2012)
    assert "обратный диапазон невозможен" in capsys.readouterr().out


def test_formatter_print_movies(capsys):
    formatter.print_movies(
        [
            {"title": "Avatar", "release_year": 2009},
            {"title": "Batman", "release_year": 1989},
        ],
        start_number=11,
    )
    output = capsys.readouterr().out
    assert "11. Avatar (2009)" in output
    assert "12. Batman (1989)" in output


def test_formatter_page_info(capsys):
    formatter.print_page_info(offset=10, count=10, total=25)
    assert "11-20 из 25" in capsys.readouterr().out
