import time
from abc import ABC, abstractmethod
from typing import Dict

import requests

from ..core.exceptions import ApiRequestError
from .config import ParserConfig


class BaseApiClient(ABC):
    def __init__(self, config: ParserConfig):
        self.config = config

    @abstractmethod
    def fetch_rates(self) -> Dict[str, float]:
        pass

    def _make_request(self, url: str, params: Dict = None) -> Dict:
        for attempt in range(self.config.MAX_RETRIES):
            try:
                response = requests.get(url, 
                                        params=params, 
                                        timeout=self.config.REQUEST_TIMEOUT
                                        )
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                if attempt == self.config.MAX_RETRIES - 1:
                    raise ApiRequestError(f"Network error: {str(e)}")
                time.sleep(self.config.RETRY_DELAY)
        raise ApiRequestError("Max retries exceeded")


class CoinGeckoClient(BaseApiClient):
    def fetch_rates(self) -> Dict[str, float]:
        crypto_ids = [
            self.config.CRYPTO_ID_MAP[code]
            for code in self.config.CRYPTO_CURRENCIES
            if code in self.config.CRYPTO_ID_MAP
        ]

        if not crypto_ids:
            return {}

        params = {
            "ids": ",".join(crypto_ids),
            "vs_currencies": self.config.BASE_CURRENCY.lower(),
        }

        try:
            data = self._make_request(self.config.COINGECKO_URL, params)
            rates = {}

            for crypto_code, crypto_id in self.config.CRYPTO_ID_MAP.items():
                base_currency = self.config.BASE_CURRENCY.lower()
                if crypto_id in data and base_currency in data[crypto_id]:
                    rate_key = f"{crypto_code}_{self.config.BASE_CURRENCY}"
                    rates[rate_key] = data[crypto_id][self.config.BASE_CURRENCY.lower()]

            return rates

        except ApiRequestError:
            raise
        except Exception as e:
            raise ApiRequestError(f"CoinGecko parsing error: {str(e)}")


class ExchangeRateApiClient(BaseApiClient):
    def fetch_rates(self) -> Dict[str, float]:
        if self.config.EXCHANGERATE_API_KEY == "demo-key":
            return self._get_demo_rates()

        api_url = self.config.EXCHANGERATE_API_URL
        api_key = self.config.EXCHANGERATE_API_KEY
        url = f"{api_url}/{api_key}/latest/{self.config.BASE_CURRENCY}"

        try:
            data = self._make_request(url)

            if data.get("result") != "success":
                error_type = data.get("error-type", "Unknown error")
                raise ApiRequestError(f"API error: {error_type}")

            rates = {}
            for currency in self.config.FIAT_CURRENCIES:
                if currency in data.get("conversion_rates", {}):
                    rate_key = f"{currency}_{self.config.BASE_CURRENCY}"
                    rates[rate_key] = data["conversion_rates"][currency]

            return rates

        except ApiRequestError:
            raise
        except Exception as e:
            raise ApiRequestError(f"ExchangeRate-API parsing error: {str(e)}")

    def _get_demo_rates(self) -> Dict[str, float]:
        demo_rates = {
            "EUR_USD": 0.9271,
            "GBP_USD": 0.8092,
            "RUB_USD": 0.01016,
            "JPY_USD": 0.0067,
            "CNY_USD": 0.1385,
        }
        return demo_rates