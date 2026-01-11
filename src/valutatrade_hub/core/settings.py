import json
import os
from typing import Any, Dict


class SettingsLoader:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SettingsLoader, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._config: Dict[str, Any] = {}
            self._load_config()
            self._initialized = True

    def _load_config(self) -> None:
        default_config = {
            "data_directory": "data",
            "rates_ttl_seconds": 300,
            "default_base_currency": "USD",
            "log_file": "logs/actions.log",
            "log_level": "INFO",
            "log_max_size_mb": 10,
            "log_backup_count": 5,
        }

        try:
            if os.path.exists("config.json"):
                with open("config.json", "r", encoding="utf-8") as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
        except Exception:
            pass

        self._config = default_config

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)

    def reload(self) -> None:
        self._load_config()

    def set(self, key: str, value: Any) -> None:
        self._config[key] = value