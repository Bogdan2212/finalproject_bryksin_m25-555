import logging
from typing import Dict

from .api_clients import CoinGeckoClient, ExchangeRateApiClient
from .config import ParserConfig
from .storage import RatesStorage


class RatesUpdater:
    def __init__(self, config: ParserConfig = None):
        self.config = config or ParserConfig()
        self.storage = RatesStorage(self.config)
        self.logger = logging.getLogger("valutatrade.parser")

        self.clients = {
            "coingecko": CoinGeckoClient(self.config),
            "exchangerate": ExchangeRateApiClient(self.config),
        }

    def run_update(self, source: str = None) -> Dict[str, int]:
        self.logger.info("Starting rates update...")

        all_rates = {}
        results = {}

        clients_to_update = {}
        if source and source in self.clients:
            clients_to_update[source] = self.clients[source]
        else:
            clients_to_update = self.clients

        for client_name, client in clients_to_update.items():
            try:
                self.logger.info(f"Fetching rates from {client_name}...")
                rates = client.fetch_rates()
                all_rates.update(rates)
                results[client_name] = len(rates)
                self.logger.info(f"{client_name}: OK ({len(rates)} rates)")

                self.storage.save_historical_record(rates, client_name)

            except Exception as e:
                self.logger.error(f"{client_name}: Failed - {str(e)}")
                results[client_name] = f"Error: {str(e)}"

        if all_rates:
            source_str = source if source else "multiple"
            self.storage.save_current_rates(all_rates, source_str)
            file_path = self.config.RATES_FILE_PATH
            self.logger.info(f"Writing {len(all_rates)} rates to {file_path}")

        return results