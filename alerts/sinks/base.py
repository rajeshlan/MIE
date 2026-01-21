# alerts/sinks/base.py

from abc import ABC, abstractmethod
from alerts.events import AlertEvent


class AlertSink(ABC):
    @abstractmethod
    def emit(self, event: AlertEvent):
        pass
