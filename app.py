"""Браузерная версия Film Search System на Flask."""

from flask import Flask, render_template, request, redirect, url_for

import mongodb_connector
from config import PAGE_SIZE
from mysql_connector import (
    connect_mysql,
    count_by_genre_and_years,
    count_by_keyword,
    get_categories,
    get_year_range,
    search_by_genre_and_years,
    search_by_keyword,
)

app = Flask(__name__)


def get_db_connections():
    # Один общий вход: Flask получает соединения с обеими БД.
    mysql = connect_mysql()
    mongo = mongodb_connector.connect_mongodb()
    return mysql, mongo


def close_db_connections(mysql):
    if mysql is not None:
        mysql.close()
    mongodb_connector.close_mongodb()


@app.context_processor
def inject_common():
    return {
        "page_size": PAGE_SIZE,
    }


def make_pagination_url(endpoint, page, query_args=None):
    """Создаёт корректную ссылку пагинации и сохраняет параметры текущего поиска."""
    args = dict(query_args) if query_args is not None else request.args.to_dict(flat=True)
    args["page"] = page
    return url_for(endpoint, **args)


@app.route("/")


def _prepare_stat_rows(rows, popular=False):
    """Преобразует MongoDB-агрегацию в простой формат для Jinja2.

    В шаблоне не нужно разбирать MongoDB-документ вручную. Это также
    защищает интерфейс от старых/неполных записей в истории.
    """
    prepared = []
    for row in rows:
        query = row.get("_id") or {}
        search_type = query.get("search_type", "")
        params = query.get("params") or {}

        if search_type == "keyword":
            title = str(params.get("keyword", "—"))
            details = "Ключевое слово"
        elif search_type == "genre__years_range":
            title = str(params.get("genre", "—"))
            details = str(params.get("years_range", "—"))
        else:
            title = search_type or "Неизвестный запрос"
            details = str(params)

        prepared.append({
            "title": title,
            "details": details,
            "frequency": row.get("frequency", 0) if popular else None,
            "results_count": row.get("results_count", 0),
            "timestamp": row.get("timestamp"),
        })
    return prepared


def index():
    mysql, mongo = get_db_connections()
    if mysql is None:
        return render_template(
            "error.html",
            message="Не удалось подключиться к MySQL.",
        ), 500

    try:
        min_year, max_year = get_year_range(mysql)
        categories = get_categories(mysql)
        return render_template(
            "index.html",
            min_year=min_year,
            max_year=max_year,
            categories=categories,
        )
    finally:
        close_db_connections(mysql)


@app.route("/search")
def search():
    # 1) считаем все результаты, 2) вычисляем страницу, 3) читаем только её.
    keyword = request.args.get("keyword", "").strip()
    if not keyword:
        return redirect(url_for("index"))

    requested_page = max(request.args.get("page", 1, type=int), 1)

    mysql, mongo = get_db_connections()
    if mysql is None:
        return render_template(
            "error.html",
            message="Не удалось подключиться к MySQL.",
        ), 500

    try:
        total = count_by_keyword(mysql, keyword)
        if total is None:
            return render_template(
                "error.html",
                message="Ошибка подсчёта результатов.",
            ), 500

        total_pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)

        # A page outside the available range is redirected to the last page.
        page = min(requested_page, total_pages)

        # Save a search only once, on the first page.
        if mongo is not None and page == 1:
            mongodb_connector.save_search(
                mongo,
                "keyword",
                {"keyword": keyword},
                total,
            )

        offset = (page - 1) * PAGE_SIZE
        movies = (
            search_by_keyword(mysql, keyword, PAGE_SIZE, offset)
            if total
            else []
        )

        query_args = {"keyword": keyword}
        return render_template(
            "results.html",
            title=f'Поиск: "{keyword}"',
            movies=movies,
            total=total,
            page=page,
            total_pages=total_pages,
            prev_url=(
                make_pagination_url("search", page - 1, query_args)
                if page > 1 else None
            ),
            next_url=(
                make_pagination_url("search", page + 1, query_args)
                if page < total_pages else None
            ),
            empty_message="Фильмы не найдены.",
        )
    finally:
        close_db_connections(mysql)


@app.route("/genre")
def genre_search():
    # Все фильтры передаются через query string и сохраняются при пагинации.
    genre_id = request.args.get("genre_id", type=int)
    start_year = request.args.get("start_year", type=int)
    end_year = request.args.get("end_year", type=int)
    requested_page = max(request.args.get("page", 1, type=int), 1)

    mysql, mongo = get_db_connections()
    if mysql is None:
        return render_template(
            "error.html",
            message="Не удалось подключиться к MySQL.",
        ), 500

    try:
        categories = get_categories(mysql)
        min_year, max_year = get_year_range(mysql)

        if genre_id is None or start_year is None or end_year is None:
            return render_template(
                "genre.html",
                categories=categories,
                min_year=min_year,
                max_year=max_year,
                error=None,
            )

        if not any(c["category_id"] == genre_id for c in categories):
            return render_template(
                "genre.html",
                categories=categories,
                min_year=min_year,
                max_year=max_year,
                error="Выбранный жанр не существует.",
            )

        if (
            start_year < min_year
            or start_year > max_year
            or end_year < min_year
            or end_year > max_year
        ):
            return render_template(
                "genre.html",
                categories=categories,
                min_year=min_year,
                max_year=max_year,
                error=f"Годы должны быть в диапазоне {min_year}-{max_year}.",
            )

        if start_year > end_year:
            return render_template(
                "genre.html",
                categories=categories,
                min_year=min_year,
                max_year=max_year,
                error="Год «от» не может быть больше года «до».",
            )

        category = next(c for c in categories if c["category_id"] == genre_id)

        total = count_by_genre_and_years(
            mysql, genre_id, start_year, end_year
        )

        total = total or 0
        total_pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
        page = min(requested_page, total_pages)

        # A page change must not create another popularity/statistics record.
        if mongo is not None and page == 1:
            mongodb_connector.save_search(
                mongo,
                "genre__years_range",
                {
                    "genre": category["name"],
                    "years_range": f"{start_year}-{end_year}",
                },
                total,
            )

        offset = (page - 1) * PAGE_SIZE
        movies = (
            search_by_genre_and_years(
                mysql,
                genre_id,
                start_year,
                end_year,
                PAGE_SIZE,
                offset,
            )
            if total
            else []
        )

        query_args = {
            "genre_id": genre_id,
            "start_year": start_year,
            "end_year": end_year,
        }
        return render_template(
            "results.html",
            title=f'{category["name"]} • {start_year}-{end_year}',
            movies=movies,
            total=total,
            page=page,
            total_pages=total_pages,
            prev_url=(
                make_pagination_url("genre_search", page - 1, query_args)
                if page > 1 else None
            ),
            next_url=(
                make_pagination_url("genre_search", page + 1, query_args)
                if page < total_pages else None
            ),
            empty_message="По заданным условиям фильмы не найдены.",
        )
    finally:
        close_db_connections(mysql)


@app.route("/genres")
def genres():
    mysql, mongo = get_db_connections()
    if mysql is None:
        return render_template(
            "error.html",
            message="Не удалось подключиться к MySQL.",
        ), 500
    try:
        return render_template(
            "genres.html",
            categories=get_categories(mysql),
        )
    finally:
        close_db_connections(mysql)


@app.route("/years")
def years():
    mysql, mongo = get_db_connections()
    if mysql is None:
        return render_template(
            "error.html",
            message="Не удалось подключиться к MySQL.",
        ), 500
    try:
        min_year, max_year = get_year_range(mysql)
        return render_template(
            "years.html",
            min_year=min_year,
            max_year=max_year,
        )
    finally:
        close_db_connections(mysql)


@app.route("/statistics")
def statistics():
    # Статистика строится MongoDB aggregation: group -> frequency -> top 5.
    mysql, mongo = get_db_connections()
    if mysql is None:
        return render_template(
            "error.html",
            message="Не удалось подключиться к MySQL.",
        ), 500

    try:
        popular = []
        recent = []

        if mongo is not None:
            collection = mongodb_connector._collection(mongo)

            popular_pipeline = [
                # Берём только записи текущего формата истории поиска.
                {"$match": {
                    "search_type": {"$in": ["keyword", "genre__years_range"]},
                    "params": {"$type": "object"},
                }},
                # Сначала ставим самые новые записи первыми.
                # Тогда $first даст актуальное количество результатов.
                {"$sort": {"timestamp": -1}},
                {
                    "$group": {
                        "_id": {
                            "search_type": "$search_type",
                            "params": "$params",
                        },
                        "frequency": {"$sum": 1},
                        "timestamp": {"$first": "$timestamp"},
                        "results_count": {"$first": "$results_count"},
                    }
                },
                {"$sort": {"frequency": -1, "timestamp": -1}},
                {"$limit": 5},
            ]

            recent_pipeline = [
                {"$match": {
                    "search_type": {"$in": ["keyword", "genre__years_range"]},
                    "params": {"$type": "object"},
                }},
                {"$sort": {"timestamp": -1}},
                {
                    "$group": {
                        "_id": {
                            "search_type": "$search_type",
                            "params": "$params",
                        },
                        "timestamp": {"$first": "$timestamp"},
                        "results_count": {"$first": "$results_count"},
                    }
                },
                {"$sort": {"timestamp": -1}},
                {"$limit": 5},
            ]

            popular = _prepare_stat_rows(
                list(collection.aggregate(popular_pipeline)),
                popular=True,
            )
            recent = _prepare_stat_rows(list(collection.aggregate(recent_pipeline)))

        return render_template(
            "statistics.html",
            popular=popular,
            recent=recent,
        )
    finally:
        close_db_connections(mysql)


@app.errorhandler(404)
def not_found(_error):
    return render_template(
        "error.html",
        message="Страница не найдена.",
    ), 404


@app.errorhandler(500)
def server_error(_error):
    return render_template(
        "error.html",
        message="Внутренняя ошибка сервера.",
    ), 500


if __name__ == "__main__":
    app.run(debug=True)
