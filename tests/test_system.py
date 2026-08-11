import pytest
from unittest.mock import MagicMock
from fulfillment_service.circuit_breaker import CircuitBreaker
from fulfillment_service.exceptions import CircuitBreakerOpenException
from inventory_service.manager import InventoryManager
from inventory_service.exceptions import InsufficientStockError

def test_circuit_breaker_opens_after_failures():
    cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=1.0)
    mock_func = MagicMock(side_effect=Exception("Connection Error"))

    with pytest.raises(Exception):
        cb.call(mock_func)
    assert cb.state == "CLOSED"

    with pytest.raises(Exception):
        cb.call(mock_func)
    assert cb.state == "OPEN"

    with pytest.raises(CircuitBreakerOpenException):
        cb.call(mock_func)

def test_idempotency_prevents_double_reservation(tmp_path):
    mgr = InventoryManager(data_dir=str(tmp_path))
    mgr.create_warehouse("W1", "North", "US", "123 St")
    mgr.add_item("I1", "W1", "SKU-TEST", "Test Item", 10, 50.0)

    res1 = mgr.reserve_stock("idem-100", "SKU-TEST", 2)
    assert res1["quantity"] == 2

    res2 = mgr.reserve_stock("idem-100", "SKU-TEST", 2)
    assert res2 == res1

    stock = mgr.get_stock_by_sku("SKU-TEST")
    assert stock["total_available"] == 8

def test_insufficient_stock_exception(tmp_path):
    mgr = InventoryManager(data_dir=str(tmp_path))
    mgr.create_warehouse("W1", "North", "US", "123 St")
    mgr.add_item("I1", "W1", "SKU-SMALL", "Small Stock", 1, 10.0)

    with pytest.raises(InsufficientStockError):
        mgr.reserve_stock("idem-200", "SKU-SMALL", 5)