"""Проверки URL-пагинации браузерной версии."""

import app


def test_search_pagination_keeps_keyword():
    with app.app.test_request_context("/search?keyword=king&page=1"):
        url = app.make_pagination_url("search", 2, {"keyword": "king"})
        assert url == "/search?keyword=king&page=2"


def test_genre_pagination_keeps_all_filters():
    with app.app.test_request_context("/genre?genre_id=3&start_year=2005&end_year=2010&page=1"):
        url = app.make_pagination_url(
            "genre_search",
            2,
            {"genre_id": 3, "start_year": 2005, "end_year": 2010},
        )
        assert "genre_id=3" in url
        assert "start_year=2005" in url
        assert "end_year=2010" in url
        assert "page=2" in url
