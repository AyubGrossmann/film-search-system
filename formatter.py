"""Форматирование вывода консольной версии.

Главная идея: форматирование не содержит бизнес-логику поиска.
Функции здесь только красиво показывают уже найденные данные.
"""

import os
import sys

try:
    from colorama import Fore, Style, init

    # Colorama автоматически работает в обычном терминале.
    # В тестах/перенаправленном выводе ANSI-коды отключаются.
    init(autoreset=True, strip=not sys.stdout.isatty())
except ImportError:  # pragma: no cover - зависит от окружения
    class _Empty:
        BLACK = RED = GREEN = YELLOW = BLUE = MAGENTA = CYAN = WHITE = ""
        RESET = RESET_ALL = BRIGHT = ""

    Fore = Style = _Empty()


def _paint(text, color):
    """Добавляет цвет только в интерактивном терминале.

    Это важно для pytest: тест должен видеть обычный текст
    ``11. Avatar (2009)``, а не текст с ANSI-кодами внутри строки.
    """
    # pytest captures stdout; in that case ANSI-codes would break
    # assertions such as "11. Avatar (2009)".
    if (
        not sys.stdout.isatty()
        or "PYTEST_CURRENT_TEST" in os.environ
        or os.getenv("NO_COLOR")
    ):
        return text
    return f"{color}{text}{Style.RESET_ALL}"


def print_movies(movies, start_number=1):
    """Печатает фильмы с порядковыми номерами."""
    if not movies:
        print(_paint("Фильмы не найдены.", Fore.YELLOW))
        return

    for index, movie in enumerate(movies, start=start_number):
        # Вся строка остаётся непрерывной, поэтому её легко читать
        # человеку и проверять автоматическим тестом.
        line = f"{index}. {movie['title']} ({movie['release_year']})"
        print(_paint(line, Fore.CYAN))


def print_page_info(offset, count, total):
    """Показывает диапазон результатов текущей страницы."""
    if total == 0:
        print(_paint("Всего результатов: 0", Fore.YELLOW))
        return

    first = offset + 1
    last = offset + count
    text = f"\nПоказаны результаты {first}-{last} из {total}."
    print(_paint(text, Fore.GREEN))


def print_categories(categories):
    """Печатает список жанров с номерами."""
    print(_paint("\n===== Жанры =====", Fore.MAGENTA))
    for index, category in enumerate(categories, start=1):
        number = _paint(f"{index:>2}.", Fore.CYAN)
        print(f"{number} {category['name']}")
