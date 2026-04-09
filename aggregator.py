"""Модуль для сбора взаимодействий (interactions) из найденных файлов Medscape."""
import json
from pathlib import Path
from typing import List, Dict, Any
from common import CommonConfig

class InteractionsAggregator:
    """Собирает взаимодействия (interactions) для ЛС, найденных на этапе matcher."""

    def __init__(self, config: CommonConfig, matches: List[Dict[str, str]]):
        self.config = config
        self.matches = matches
        self.aggregated: List[Dict[str, Any]] = []  # теперь список, а не словарь

    def aggregate(self) -> List[Dict[str, Any]]:
        """
        Обходит файлы из matches, извлекает поле 'interactions' и формирует список:
        [
            {
                "medscape_name": "нормализованное_название_из_medscape",
                "interactions": [ ... ]   # оригинальные объекты взаимодействий
            },
            ...
        ]
        """
        #unique_classification_types = set()
        
        medscape_dir = self.config.MEDSCAPE_DIR
        for match in self.matches:
            filename = match["fileNameMedscape"]
            # Используем drugNameMedscape как основное название для вывода
            medscape_name = match.get("drugNameMedscape", "")
            if not medscape_name:
                print(f"Пропуск: нет drugNameMedscape для файла {filename}")
                continue

            file_path = medscape_dir / filename
            if not file_path.exists():
                print(f"Файл {file_path} не найден, пропускаем")
                continue

            interactions = self._extract_interactions(file_path)
            grouped = {
                        "Противопоказано": [],
                        "Серьезный": [],
                        "Внимательно следите": [],
                        "Незначительный": []
                    }
            if interactions:
                items = interactions if isinstance(interactions, list) else [interactions]
                for item in items:
                    cls_type = item.get("classification_type")
                    #     if cls_type:  # отсекаем None и пустые строки
                    #         unique_classification_types.add(cls_type) 
                    if cls_type in grouped:
                        # 2. Кладём взаимодействие в нужную категорию
                        # Убираем classification_type, т.к. оно теперь имя ключа
                        grouped[cls_type].append({
                            "interaction_with": item.get("interaction_with", ""),
                            "description": item.get("description", {})
                        })
                    else:
                        # Защита от неизвестных типов в будущих данных
                        print(f"Неизвестный тип '{cls_type}' в файле {filename}, пропущен")
                self.aggregated.append({
                    "medscape_name": medscape_name,
                    "interactions": grouped
                }) 
            else:
                # Диагностика: выводим имя файла, для которого не нашли interactions
                print(f"ПРЕДУПРЕЖДЕНИЕ: для файла {filename} (препарат {medscape_name}) interactions не найдены или пусты")
        self._save_aggregated()
        #print(f"значения поля classification_type :{unique_classification_types}")
        return self.aggregated

    def _extract_interactions(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Извлекает список взаимодействий из JSON-файла Medscape.
        Ожидается поле 'interactions' (массив объектов).
        Возвращает оригинальные объекты без изменений.
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Ищем поле "interactions" (регистр важен, обычно так и есть)
            if "interactions" in data and isinstance(data["interactions"], list):
                return data["interactions"]  # возвращаем как есть, без нормализации
            else:
                print(f"В файле {file_path.name} нет поля 'interactions' или оно не является списком")
                return []
        except Exception as e:
            print(f"Ошибка извлечения взаимодействий из {file_path}: {e}")
            return []

    def _save_aggregated(self, output_path: Path = None) -> None:
        """Сохраняет агрегированные данные в JSON-файл (список)."""
        output_path = output_path or self.config.AGGREGATED_JSON
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.aggregated, f, indent=2, ensure_ascii=False)
        print(f"Агрегированные взаимодействия сохранены в {output_path}")