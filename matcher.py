"""Модуль для поиска соответствий между drugs.json и содержимым файлов Medscape (многопоточная версия)."""
import json
from pathlib import Path
from typing import List, Dict, Set, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from common import CommonConfig, normalize_name

class MedscapeMatcher:
    """
    Сопоставляет названия ЛС из drugs.json с содержимым файлов Medscape.
    Ищет совпадения в полях 'name' и 'other_names' каждого JSON-файла.
    Обрабатывает файлы параллельно в несколько потоков.
    """

    def __init__(self, config: CommonConfig, drugs_list: List[str], max_workers: int = 2):
        self.config = config
        self.drugs_list = drugs_list          # нормализованные названия из drugs.json 
        self.max_workers = max_workers        # количество потоков
        self.matches: List[Dict[str, str]] = []

    def find_matches(self) -> List[Dict[str, str]]:
        """Ищет файлы, в которых встречается хотя бы одно ЛС из drugs_list (многопоточно)."""
        medscape_dir = self.config.MEDSCAPE_DIR
        if not medscape_dir.exists():
            raise FileNotFoundError(f"Директория Medscape не найдена: {medscape_dir}")

        # Для быстрого поиска создаём множество нормализованных названий из drugs.json
        drugs_set = set(self.drugs_list)
        # Получаем список всех JSON-файлов
        json_files = list(medscape_dir.glob("*.json"))
        if not json_files:
            print("В директории Medscape нет JSON-файлов.")
            return []

        print(f"Найдено {len(json_files)} JSON-файлов. Запуск обработки в {self.max_workers} потоках...")

        # Список для сбора результатов (потокобезопасен, так как каждый поток возвращает свой результат)
        matches_result = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Отправляем каждый файл на обработку в отдельный поток
            future_to_file = {executor.submit(self._process_file, file_path, drugs_set): file_path
                              for file_path in json_files}

            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    match = future.result()
                    if match:
                        matches_result.append(match)
                except Exception as e:
                    print(f"Ошибка при обработке файла {file_path.name}: {e}")

        self.matches = matches_result
        self._save_matches()
        return self.matches

    def _process_file(self, file_path: Path, drugs_set: Set[str]) -> Optional[Dict[str, str]]:
        """
        Обрабатывает один JSON-файл:
        - извлекает названия ЛС из файла
        - нормализует их
        - ищет пересечение с drugs_set
        Возвращает словарь с совпадением или None.
        """
        candidate_names = self._extract_drug_names_from_file(file_path)
        if not candidate_names:
            return None

        normalized_candidates = [normalize_name(n, self.config) for n in candidate_names]
        matched_drugs = drugs_set.intersection(normalized_candidates)

        if matched_drugs:
            drug_name = next(iter(matched_drugs))
            original_name = candidate_names[normalized_candidates.index(drug_name)]
            return {
                "drugName": drug_name,
                "drugNameMedscape": normalize_name(original_name, self.config),
                "fileNameMedscape": file_path.name
            }
        return None

    def _extract_drug_names_from_file(self, file_path: Path) -> List[str]:
        """
        Извлекает из JSON-файла Medscape список названий ЛС:
        - значение поля config.MEDSCAPE_NAME_FIELD (если есть)
        - все элементы списка config.MEDSCAPE_OTHER_NAMES_FIELD (если есть)
        Возвращает список уникальных названий в том виде, как они записаны в файле.
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            names = []
            # Основное название
            if self.config.MEDSCAPE_NAME_FIELD in data:
                main_name = data[self.config.MEDSCAPE_NAME_FIELD]
                if isinstance(main_name, str) and main_name.strip():
                    names.append(main_name.strip())

            # Альтернативные названия
            if self.config.MEDSCAPE_OTHER_NAMES_FIELD in data:
                other = data[self.config.MEDSCAPE_OTHER_NAMES_FIELD]
                if isinstance(other, list):
                    for item in other:
                        if isinstance(item, str) and item.strip():
                            names.append(item.strip())
                elif isinstance(other, str) and other.strip():
                    names.append(other.strip())

            # Удаляем дубликаты, сохраняя порядок
            seen = set()
            unique_names = []
            for n in names:
                if n not in seen:
                    seen.add(n)
                    unique_names.append(n)
            return unique_names

        except Exception as e:
            print(f"Ошибка чтения {file_path}: {e}")
            return []

    def _save_matches(self, output_path: Path = None) -> None:
        output_path = output_path or self.config.MATCHED_JSON
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.matches, f, indent=2, ensure_ascii=False)
        print(f"Найдено соответствий: {len(self.matches)}. Результат в {output_path}")