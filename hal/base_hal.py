"""
NexCluster - Base Hardware Abstraction Layer
Defines the standard interface for sensor polling and button event handling.
"""

from abc import ABC, abstractmethod
from core.vehicle_state import VehicleState

class BaseHAL(ABC):
    def __init__(self, state: VehicleState):
        self.state = state
        self._running = False

    @abstractmethod
    def start(self):
        """Start reading sensors and monitoring GPIO inputs."""
        pass

    @abstractmethod
    def stop(self):
        """Cleanly release GPIO and I2C hardware resources."""
        pass
