"""Функции проверки пользовательского ввода."""


def get_non_empty_text(prompt):
    """Получает непустой текст и удаляет пробелы по краям."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Ошибка: поле не может быть пустым. Попробуйте ещё раз.")


def get_int(prompt, min_value=None, max_value=None):
    """Получает целое число и проверяет допустимый диапазон."""
    while True:
        value = input(prompt).strip()
        try:
            number = int(value)
        except ValueError:
            print("Ошибка: необходимо ввести целое число.")
            continue

        if min_value is not None and number < min_value:
            print(f"Ошибка: число не может быть меньше {min_value}.")
            continue
        if max_value is not None and number > max_value:
            print(f"Ошибка: число не может быть больше {max_value}.")
            continue
        return number


def get_year(prompt, min_year, max_year):
    """Получает год и проверяет его относительно диапазона БД."""
    return get_int(prompt, min_year, max_year)


def get_year_range_input(min_year, max_year):
    """Получает нижнюю и верхнюю границы диапазона годов."""
    while True:
        start_year = get_year(
            f"Введите год от ({min_year}-{max_year}): ",
            min_year,
            max_year,
        )
        end_year = get_year(
            f"Введите год до ({min_year}-{max_year}): ",
            min_year,
            max_year,
        )

        if start_year > end_year:
            print(
                "Ошибка: обратный диапазон невозможен. "
                "Год 'до' не может быть меньше года 'от'."
            )
            continue
        return start_year, end_year
