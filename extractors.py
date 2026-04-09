"""Модуль для извлечения списка лекарственных средств из Excel."""
import json
from pathlib import Path
from typing import List

import pandas as pd
from common import CommonConfig, normalize_name

class DrugListExtractor:
    """Извлекает и нормализует названия ЛС из Excel-файла."""

    def __init__(self, config: CommonConfig = None):
        self.config = config or CommonConfig()
        self.drugs_normalized: List[str] = []

    def load_from_excel(self) -> List[str]:
        df = pd.read_excel(
            self.config.EXCEL_PATH,
            sheet_name=self.config.EXCEL_SHEET_NAME,
            engine="openpyxl"
        )
        if self.config.EXCEL_DRUG_COLUMN not in df.columns:
            raise ValueError(f"Колонка '{self.config.EXCEL_DRUG_COLUMN}' не найдена в Excel")

        raw_names = df[self.config.EXCEL_DRUG_COLUMN].dropna().astype(str).tolist()
        self.drugs_normalized = [normalize_name(name, self.config) for name in raw_names]
        return self.drugs_normalized

    def save_drugs_list(self, output_path: Path = None) -> None:
        if not self.drugs_normalized:
            self.load_from_excel()
        output_path = output_path or self.config.DRUGS_JSON
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.drugs_normalized, f, indent=2, ensure_ascii=False)
        print(f"Список ЛС сохранён в {output_path}")