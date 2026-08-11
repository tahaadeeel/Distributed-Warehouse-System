class OrderException(Exception): pass
class DuplicateError(OrderException): pass
class NotFoundError(OrderException): pass
class InvalidStateError(OrderException): pass