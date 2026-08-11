import time
from fulfillment_service.exceptions import CircuitBreakerOpenException

class CircuitBreaker:
    def __init__(self, failure_threshold=3, cooldown_seconds=5.0):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self.failure_count = 0
        self.state = "CLOSED"
        self.last_state_change = time.time()

    def call(self, func, *args, **kwargs):
        now = time.time()
        if self.state == "OPEN":
            if now - self.last_state_change > self.cooldown_seconds:
                self.state = "HALF-OPEN"
                self.last_state_change = now
            else:
                raise CircuitBreakerOpenException("Circuit breaker is OPEN. Short-circuiting call.")

        try:
            result = func(*args, **kwargs)
            if self.state in ["HALF-OPEN", "CLOSED"]:
                self.failure_count = 0
                self.state = "CLOSED"
            return result
        except Exception as e:
            self.failure_count += 1
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
                self.last_state_change = now
            raise e