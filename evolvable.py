from abc import ABC, abstractmethod

class AbstractEvolvable(ABC):
    @property
    @abstractmethod
    def system(self):
        pass

    @property
    @abstractmethod
    def channel_to_framework(self):
        pass

    @property
    @abstractmethod
    def channel_to_code(self):
        pass

    @abstractmethod
    def update_framework(self):
        pass

    @abstractmethod
    def update_code(self):
        pass

    @abstractmethod
    def evolve(self, *args, **kwargs):
        pass

class BaseEvolvable(AbstractEvolvable):
    def __init__(self, system):
        self._system = system

    @property
    def system(self):
        return self._system

    @abstractmethod
    def evolve(self, *args, **kwargs):
        pass

    def plot_trace(self, *args):
        ...

class GravityEvolvable(BaseEvolvable):
    def __init__(self, system, timestep):
        super().__init__(system)
        self.timestep = timestep

    def evolve(self, ):
        pass

class BridgeEvolvable(BaseEvolvable):
    def __init__(self, system, timestep, ):
        super().__init__(system)
        self.timestep = timestep
    
    def evolve(self, ):
        pass
    
class Evolvable(BaseEvolvable):
    """convenient wrapper that creates different kind of evolvable instances based on input arguments"""
    def __init__(self, system, timestep, ):
        super().__init__(system)
        self.timestep = timestep
    
    def evolve(self, ):
        pass

class IAPETUSEEvolvable(Evolvable):
    def stopping_condition(self):
        ...
