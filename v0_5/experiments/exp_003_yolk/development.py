"""Age and a finite maintenance subsidy. No behavioral or growth schedule."""
from dataclasses import dataclass, replace
from math import isfinite


@dataclass(frozen=True)
class Development:
    age: int
    yolk: float

    def __post_init__(self):
        if self.age < 0 or not isfinite(self.yolk) or self.yolk < 0:
            raise ValueError("Invalid developmental state")

    def advance(self, demand):
        """Pay maintenance first from yolk. Return the remaining usable debit."""
        if not isfinite(demand) or demand < 0:
            raise ValueError("Invalid maintenance cost")
        paid = min(self.yolk, demand)
        return Development(self.age + 1, self.yolk - paid), demand - paid

    def prepare(self, config, controller):
        # The same debit enters the body and the correction used by learning.
        later, cost = self.advance(config.metabolic_cost)
        return later, replace(config, metabolic_cost=cost), replace(controller, basal_cost=cost)
