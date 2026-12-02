from datetime import datetime
from typing import List, Optional

from models.data import CaloriesLog, CaloriesResponse
from models.enums import Period


class CaloriesResponseBuilder:
    def __init__(self):
        self._period: Optional[Period] = None
        self._window_from: Optional[str] = None
        self._to: Optional[str] = None
        self._total_calories: Optional[int] = None
        self._count: Optional[int] = None
        self._logs: List[CaloriesLog] = []

    def set_window(self, period, window_from: datetime, to: datetime):
        self._period = period
        self._window_from = window_from.strftime("%Y-%m-%dT%H:%M:%S")
        self._to = to.strftime("%Y-%m-%dT%H:%M:%S")
        return self

    def add_totals(self, total_calories, count):
        self._total_calories = total_calories
        self._count = count
        return self

    def add_logs(self, logs):
        self._logs = list(logs)
        return self

    def get_result(self):
        return CaloriesResponse(
            period=self._period,
            window_from=self._window_from,
            to=self._to,
            total_calories=self._total_calories,
            count=self._count,
            logs=self._logs,
        )
