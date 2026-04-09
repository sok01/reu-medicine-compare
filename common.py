"""Общие утилиты и ресурсы для всех модулей приложения."""
import re
from pathlib import Path
from typing import Dict, Any

# Конфигурация по умолчанию (может быть переопределена из переменных окружения)
class CommonConfig:
    # Пути (ВЫНЕСТИ В ENV)
    EXCEL_PATH = Path("data/drugs.xlsx")
    EXCEL_SHEET_NAME = "Total"
    EXCEL_DRUG_COLUMN = "ЛС"

    MEDSCAPE_DIR = Path("data/Medscape")

    DRUGS_JSON = Path("data/drugs.json")
    MATCHED_JSON = Path("data/matched_files.json")
    AGGREGATED_JSON = Path("data/aggregated_side_effects.json")

    # Поля в JSON Medscape, где искать название ЛС
    MEDSCAPE_NAME_FIELD = "name"
    MEDSCAPE_OTHER_NAMES_FIELD = "other_names"

    # Правила нормализации строк
    NORMALIZE_REPLACE = {"-": " ", "_": " "}
    NORMALIZE_STRIP_PUNCTUATION = True

def normalize_name(name: str, config: 'CommonConfig' = None) -> str:
    """
    Приводит название к нижнему регистру, заменяет/удаляет спецсимволы.
    Используется везде для унификации сравнения названий ЛС.
    """
    if config is None:
        config = CommonConfig()
    name = name.lower().strip()
    for old, new in config.NORMALIZE_REPLACE.items():
        name = name.replace(old, new)
    if config.NORMALIZE_STRIP_PUNCTUATION:
        name = re.sub(r'[^\w\s]', '', name)
    name = re.sub(r'\s+', ' ', name)
    return name