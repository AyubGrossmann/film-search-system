"""Главный модуль консольного приложения поиска фильмов."""

import formatter

from config import PAGE_SIZE
from mongodb_connector import (
    close_mongodb,
    connect_mongodb,
    save_search,
    show_statistics_menu,
)
from mysql_connector import (
    connect_mysql,
    count_by_genre_and_years,
    count_by_keyword,
    get_categories,
    get_year_range,
    search_by_genre_and_years,
    search_by_keyword,
)
from validation import get_non_empty_text


def show_menu():
    """Показывает главное меню."""
    print("\n" + "=" * 46)
    print("        🎬  FILM SEARCH SYSTEM")
    print("=" * 46)
    print("  1. 🔎 Поиск по ключевому слову")
    print("  2. 🎭 Поиск по жанру и диапазону годов")
    print("  3. 📊 Статистика запросов")
    print("  4. 🎞️  Показать жанры")
    print("  5. 📅 Показать диапазон годов")
    print("  0. 🚪 Выход")
    print("=" * 46)


def get_genre_number(categories):
    """Выбирает жанр; Q возвращает в главное меню."""
    while True:
        value = input("Выберите номер жанра (Q — назад): ").strip()

        if value.lower() == "q":
            return None

        try:
            number = int(value)
        except ValueError:
            print("❌ Ошибка: введите целое число или Q.")
            continue

        if number < 1 or number > len(categories):
            print(f"❌ Ошибка: номер должен быть от 1 до {len(categories)}.")
            continue

        return number


def get_year_input(prompt, min_year, max_year):
    """Получает год; Q возвращает в главное меню."""
    while True:
        value = input(prompt).strip()

        if value.lower() == "q":
            return None

        try:
            year = int(value)
        except ValueError:
            print("❌ Ошибка: введите целое число или Q.")
            continue

        if year < min_year or year > max_year:
            print(
                f"❌ Ошибка: год должен быть в диапазоне "
                f"{min_year}-{max_year}."
            )
            continue

        return year


def get_year_range_with_quit(min_year, max_year):
    """Получает диапазон годов; Q на любом шаге возвращает назад."""
    while True:
        start_year = get_year_input(
            f"Введите год от ({min_year}-{max_year}) "
            f"[Q — назад]: ",
            min_year,
            max_year,
        )

        if start_year is None:
            return None

        end_year = get_year_input(
            f"Введите год до ({min_year}-{max_year}) "
            f"[Q — назад]: ",
            min_year,
            max_year,
        )

        if end_year is None:
            return None

        if start_year > end_year:
            print(
                "❌ Ошибка: обратный диапазон невозможен. "
                "Год 'до' не может быть меньше года 'от'."
            )
            continue

        return start_year, end_year


def paginate_keyword(connection, mongo_db):
    """Поиск по названию с пагинацией."""
    keyword = get_non_empty_text("\nВведите ключевое слово: ")

    total = count_by_keyword(connection, keyword)
    if total is None:
        return

    save_search(mongo_db, "keyword", {"keyword": keyword}, total)

    if total == 0:
        print("\n⚠ Фильмы не найдены.")
        return

    offset = 0

    while True:
        movies = search_by_keyword(
            connection, keyword, PAGE_SIZE, offset
        )

        formatter.print_page_info(offset, len(movies), total)
        formatter.print_movies(movies, offset + 1)

        if offset + PAGE_SIZE >= total:
            print("\n✓ Это последняя страница результатов.")
            return

        choice = input(
            "\nN — следующие 10, Q — выйти: "
        ).strip().lower()

        if choice == "n":
            offset += PAGE_SIZE
        elif choice == "q":
            return
        else:
            print("❌ Ошибка: введите N или Q.")


def paginate_genre_years(connection, mongo_db):
    """Поиск по жанру и диапазону годов с пагинацией."""
    categories = get_categories(connection)

    if not categories:
        print("❌ Жанры не удалось получить из MySQL.")
        return

    formatter.print_categories(categories)

    genre_number = get_genre_number(categories)
    if genre_number is None:
        print("\n↩ Возврат в главное меню.")
        return

    category = categories[genre_number - 1]

    min_year, max_year = get_year_range(connection)
    if min_year is None or max_year is None:
        return

    print(f"\n📅 Диапазон годов в базе: {min_year}-{max_year}")

    year_range = get_year_range_with_quit(min_year, max_year)
    if year_range is None:
        print("\n↩ Возврат в главное меню.")
        return

    start_year, end_year = year_range

    total = count_by_genre_and_years(
        connection,
        category["category_id"],
        start_year,
        end_year,
    )

    if total is None:
        return

    save_search(
        mongo_db,
        "genre__years_range",
        {
            "genre": category["name"],
            "years_range": f"{start_year}-{end_year}",
        },
        total,
    )

    if total == 0:
        print("\n⚠ Фильмы по заданным условиям не найдены.")
        return

    offset = 0

    while True:
        movies = search_by_genre_and_years(
            connection,
            category["category_id"],
            start_year,
            end_year,
            PAGE_SIZE,
            offset,
        )

        formatter.print_page_info(offset, len(movies), total)
        formatter.print_movies(movies, offset + 1)

        if offset + PAGE_SIZE >= total:
            print("\n✓ Это последняя страница результатов.")
            return

        choice = input(
            "\nN — следующие 10, Q — выйти: "
        ).strip().lower()

        if choice == "n":
            offset += PAGE_SIZE
        elif choice == "q":
            return
        else:
            print("❌ Ошибка: введите N или Q.")


def main():
    """Запускает приложение и безопасно закрывает подключения."""
    connection = connect_mysql()
    if connection is None:
        return

    mongo_db = connect_mongodb()

    try:
        while True:
            show_menu()
            choice = input("Выберите пункт: ").strip()

            if choice == "1":
                paginate_keyword(connection, mongo_db)
            elif choice == "2":
                paginate_genre_years(connection, mongo_db)
            elif choice == "3":
                show_statistics_menu(mongo_db)
            elif choice == "4":
                formatter.print_categories(get_categories(connection))
            elif choice == "5":
                min_year, max_year = get_year_range(connection)
                print(f"\nМинимальный год: {min_year}")
                print(f"Максимальный год: {max_year}")
            elif choice == "0" or choice.lower() == "q":
                print("\n👋 До свидания!")
                return
            else:
                print("❌ Ошибка: такого пункта меню нет.")

    except KeyboardInterrupt:
        print("\n\nПрограмма завершена пользователем.")
    except Exception as error:
        print("\n❌ Произошла непредвиденная ошибка.")
        print(f"Ошибка: {error}")
        print("Проверьте настройки подключения и повторите запуск.")
    finally:
        try:
            connection.close()
        finally:
            close_mongodb()


if __name__ == "__main__":
    main()
