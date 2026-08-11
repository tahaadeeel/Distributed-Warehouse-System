class FulfillmentException(Exception): pass
class CircuitBreakerOpenException(FulfillmentException): pass
class SagaExecutionError(FulfillmentException): pass
class NotFoundError(FulfillmentException): pass
class InvalidStateError(FulfillmentException): pass