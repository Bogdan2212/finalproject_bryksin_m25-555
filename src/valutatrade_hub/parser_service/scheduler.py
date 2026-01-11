import logging
from threading import Event, Thread

from .updater import RatesUpdater


class RatesScheduler:
    def __init__(self, update_interval: int = 300):
        self.update_interval = update_interval
        self.updater = RatesUpdater()
        self.stop_event = Event()
        self.thread = None
        self.logger = logging.getLogger("valutatrade.scheduler")

    def start(self) -> None:
        if self.thread and self.thread.is_alive():
            self.logger.warning("Scheduler already running")
            return

        self.stop_event.clear()
        self.thread = Thread(target=self._run, daemon=True)
        self.thread.start()
        self.logger.info(f"Scheduler started with {self.update_interval}s interval")

    def stop(self) -> None:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=5)
        self.logger.info("Scheduler stopped")

    def _run(self) -> None:
        while not self.stop_event.is_set():
            try:
                self.updater.run_update()
                self.logger.info("Scheduled update completed")
            except Exception as e:
                self.logger.error(f"Scheduled update failed: {e}")

            self.stop_event.wait(self.update_interval)

    def run_once(self) -> None:
        try:
            self.updater.run_update()
            self.logger.info("Manual update completed")
        except Exception as e:
            self.logger.error(f"Manual update failed: {e}")