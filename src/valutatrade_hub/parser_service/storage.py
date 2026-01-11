import json
import os
from datetime import datetime
from typing import Dict, List

from .config import ParserConfig


class RatesStorage:
    def __init__(self, config: ParserConfig):
        self.config = config

    def save_current_rates(self, rates: Dict[str, float], source: str) -> None:
        current_data = {
            "pairs": {},
            "last_refresh": datetime.now().isoformat(),
            "source": source
        }

        for pair, rate in rates.items():
            current_data["pairs"][pair] = {
                "rate": rate,
                "updated_at": datetime.now().isoformat(),
                "source": source
            }

        os.makedirs(os.path.dirname(self.config.RATES_FILE_PATH), exist_ok=True)
        
        temp_file = f"{self.config.RATES_FILE_PATH}.tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(current_data, f, indent=2, ensure_ascii=False)
        
        os.replace(temp_file, self.config.RATES_FILE_PATH)

    def save_historical_record(self, rates: Dict[str, float], source: str) -> None:
        timestamp = datetime.now().isoformat()
        historical_data = self._load_historical_data()

        for pair, rate in rates.items():
            from_currency, to_currency = pair.split("_")
            record_id = f"{pair}_{timestamp}"

            record = {
                "id": record_id,
                "from_currency": from_currency,
                "to_currency": to_currency,
                "rate": rate,
                "timestamp": timestamp,
                "source": source,
                "meta": {
                    "request_ms": 0,
                    "status_code": 200
                }
            }

            historical_data.append(record)

        self._save_historical_data(historical_data)

    def _load_historical_data(self) -> List[Dict]:
        try:
            with open(self.config.HISTORY_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _save_historical_data(self, data: List[Dict]) -> None:
        os.makedirs(os.path.dirname(self.config.HISTORY_FILE_PATH), exist_ok=True)
        
        temp_file = f"{self.config.HISTORY_FILE_PATH}.tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        os.replace(temp_file, self.config.HISTORY_FILE_PATH)

    def load_current_rates(self) -> Dict:
        try:
            with open(self.config.RATES_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"pairs": {}, "last_refresh": None, "source": None}