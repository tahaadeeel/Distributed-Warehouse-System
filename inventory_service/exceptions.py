class InventoryException(Exception): pass
class DuplicateError(InventoryException): pass
class NotFoundError(InventoryException): pass
class InsufficientStockError(InventoryException): pass
class IdempotencyMismatchError(InventoryException): pass