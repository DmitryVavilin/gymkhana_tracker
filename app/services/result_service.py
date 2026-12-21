"""
Сервис обработки результатов соревнований и тренировок.

Отвечает за чтение и предварительную обработку Excel-файлов.
"""

from decimal import Decimal, InvalidOperation
from io import BytesIO

from openpyxl import load_workbook

from app.models.athlete import AthleteProfile


def read_excel_file(file_content: bytes):
    """
    Открывает Excel-файл из переданных байтов.

    Возвращает активный лист книги.
    """

    file = BytesIO(file_content)
    workbook = load_workbook(file, data_only=True)

    return workbook.active


REQUIRED_COLUMNS = [
    "№",
    "Участник",
    "Очки",
    "Попытка 1",
    "Штраф 1",
    "Попытка 2",
    "Штраф 2",
    "Лучшее время",
    "% от лидера",
]


def validate_excel_headers(worksheet):
    """Проверяет заголовки Excel-файла."""

    headers = [cell.value for cell in worksheet[1]]

    if headers != REQUIRED_COLUMNS:
        raise ValueError(
            "Неверный формат Excel-файла. Используйте утверждённый шаблон."
        )

    return True


def parse_result_time(value, allow_empty=False):
    """Преобразует время MM:SS:сотые в целое число сотых секунды."""

    if value is None or str(value).strip() == "":
        if allow_empty:
            return None
        raise ValueError("Время попытки не указано.")

    value = str(value).strip().upper()

    if value == "DSQ":
        return None

    parts = value.split(":")

    if len(parts) != 3:
        raise ValueError(f"Некорректный формат времени: {value}")

    minutes, seconds, hundredths = map(int, parts)

    if minutes < 0 or not 0 <= seconds <= 59 or not 0 <= hundredths <= 99:
        raise ValueError(f"Некорректное значение времени: {value}")

    return (minutes * 60 + seconds) * 100 + hundredths


def parse_penalty(value):
    """Преобразует количество ошибок в штрафные секунды."""

    if value is None or str(value).strip() == "":
        raise ValueError("Количество ошибок не указано.")

    text = str(value).strip()

    if text == "-":
        return None

    try:
        numeric = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"Некорректное количество ошибок: {value}")

    if numeric != numeric.to_integral_value() or numeric < 0:
        raise ValueError(f"Некорректное количество ошибок: {value}")

    return int(numeric)


def parse_excel_rows(worksheet):
    """Преобразует строки Excel в список результатов."""

    results = []
    seen_start_numbers = set()

    for row_number, row in enumerate(
        worksheet.iter_rows(min_row=2, values_only=True),
        start=2,
    ):
        if all(value is None for value in row):
            continue

        if len(row) != len(REQUIRED_COLUMNS):
            raise ValueError(f"Строка {row_number}: неверное количество колонок.")

        place = int(row[0])
        start_number = str(row[1]).strip()
        points = int(row[2])

        attempt_1_time = parse_result_time(row[3])
        attempt_1_penalty = parse_penalty(row[4])

        attempt_2_time = parse_result_time(row[5])
        attempt_2_penalty = parse_penalty(row[6])

        best_time = parse_result_time(row[7], allow_empty=True)
        result_percent = Decimal(str(row[8]))

        # Проверяем соответствие времени и штрафа.
        if (attempt_1_time is None) != (attempt_1_penalty is None):
            raise ValueError(f"Строка {row_number}: ошибка в первой попытке.")

        if (attempt_2_time is None) != (attempt_2_penalty is None):
            raise ValueError(f"Строка {row_number}: ошибка во второй попытке.")

        # Вычисляем лучшее время с учётом штрафов.
        attempt_results = []

        if attempt_1_time is not None:
            attempt_results.append(attempt_1_time + attempt_1_penalty * 100)

        if attempt_2_time is not None:
            attempt_results.append(attempt_2_time + attempt_2_penalty * 100)

        expected_best_time = min(attempt_results) if attempt_results else None

        if best_time != expected_best_time:
            raise ValueError(
                f"Строка {row_number}: "
                "значение «Лучшее время» не совпадает с попытками."
            )

        if not start_number:
            raise ValueError(f"Строка {row_number}: отсутствует стартовый номер.")

        if start_number in seen_start_numbers:
            raise ValueError(
                f"Строка {row_number}: "
                f"стартовый номер {start_number} встречается повторно."
            )

        seen_start_numbers.add(start_number)

        results.append(
            {
                "place": place,
                "start_number": start_number,
                "points": points,
                "attempt_1_time": attempt_1_time,
                "attempt_1_penalty": attempt_1_penalty,
                "attempt_1_status": ("DSQ" if attempt_1_time is None else "OK"),
                "attempt_2_time": attempt_2_time,
                "attempt_2_penalty": attempt_2_penalty,
                "attempt_2_status": ("DSQ" if attempt_2_time is None else "OK"),
                "result_time": best_time,
                "result_percent": result_percent,
            }
        )

    return results


def match_athletes(results, db):
    """Находит зарегистрированных спортсменов по стартовым номерам."""

    matched_results = []

    for result in results:
        athlete = (
            db.query(AthleteProfile)
            .filter(AthleteProfile.start_number == result["start_number"])
            .first()
        )

        # Незарегистрированный спортсмен пропускается.
        if athlete is None:
            continue

        result["athlete_profile_id"] = athlete.id
        matched_results.append(result)

    return matched_results


def prepare_excel_results(file_content: bytes, db):
    """Проверяет Excel и сопоставляет результаты со спортсменами."""

    worksheet = read_excel_file(file_content)

    validate_excel_headers(worksheet)

    results = parse_excel_rows(worksheet)

    results = match_athletes(results, db)

    return results
