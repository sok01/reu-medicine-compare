"""Главный модуль приложения. Оркестрирует этапы обработки."""
import sys
import json
from common import CommonConfig
from extractors import DrugListExtractor
from matcher import MedscapeMatcher
from aggregator import InteractionsAggregator

def main():
    print("=== Медицинский матчер ЛС и побочных эффектов ===\n")

    config = CommonConfig()

    # # Этап 1: извлечение списка ЛС из Excel. В последтсвии будем получать данные из БД
    # print("1. Извлечение списка ЛС из Excel...")
    # extractor = DrugListExtractor(config)
    # drugs = extractor.load_from_excel()
    # extractor.save_drugs_list()
    # print(f"   Загружено ЛС: {len(drugs)}")

    # Этап 2: поиск соответствий в содержимом файлов Medscape
    print("\n Поиск соответствий в файлах Medscape (по полям name/other_names)...")
    with open('data/drugs.json', 'r', encoding='utf-8') as file:
     drugs = json.load(file)
    matcher = MedscapeMatcher(config, drugs, 3)
    matches = matcher.find_matches()
    print(f"   Найдено совпадений: {len(matches)}")

    if not matches:
        print("   Нет совпадений, дальнейшая агрегация невозможна.")
        sys.exit(0)

    # Этап 3: сбор побочных эффектов
    print("\n3. Сбор побочных эффектов...")
    aggregator = InteractionsAggregator(config, matches)
    aggregated = aggregator.aggregate()
    print(f"   Собрано данных по {len(aggregated)} ЛС")

    print("\n=== Готово ===")
    print(f"Файлы результатов:\n - {config.DRUGS_JSON}\n - {config.MATCHED_JSON}\n - {config.AGGREGATED_JSON}")

if __name__ == "__main__":
    main()