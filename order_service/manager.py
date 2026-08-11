import os
import json
import tempfile
import threading
from shared.http_client import HttpClient
from order_service.exceptions import DuplicateError, NotFoundError, InvalidStateError
from order_service.models.order import Order

class OrderManager:
    def __init__(self, data_dir="order_service/data"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.lock = threading.Lock()
        self.order_file = os.path.join(self.data_dir, "orders.json")
        self.http_client = HttpClient()
        self.audit_url = "http://127.0.0.1:8004/events"

        if not os.path.exists(self.order_file):
            self._save_json(self.order_file, {})

    def _load_json(self, path):
        with open(path, 'r') as f:
            return json.load(f)

    def _save_json(self, path, data):
        dir_name = os.path.dirname(path)
        fd, temp_path = tempfile.mkstemp(dir=dir_name)
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=4)
        os.replace(temp_path, path)

    def _emit_event(self, event_type, payload):
        try:
            self.http_client.post(self.audit_url, json={
                "source_service": "order_service",
                "event_type": event_type,
                "payload": payload
            })
        except Exception:
            pass

    def create_order(self, order_id, customer_name, customer_address, lines, total_amount):
        with self.lock:
            orders = self._load_json(self.order_file)
            if order_id in orders:
                raise DuplicateError("Order ID already exists")

            order = Order(order_id, customer_name, customer_address, lines, "PENDING", total_amount=total_amount)
            orders[order_id] = order.to_dict()
            self._save_json(self.order_file, orders)

            self._emit_event("ORDER_CREATED", order.to_dict())
            return order.to_dict()

    def get_order(self, order_id):
        with self.lock:
            orders = self._load_json(self.order_file)
            if order_id not in orders:
                raise NotFoundError("Order not found")
            return orders[order_id]

    def update_status(self, order_id, new_status):
        with self.lock:
            orders = self._load_json(self.order_file)
            if order_id not in orders:
                raise NotFoundError("Order not found")
            orders[order_id]["status"] = new_status
            self._save_json(self.order_file, orders)

            self._emit_event("ORDER_STATUS_CHANGED", {"order_id": order_id, "status": new_status})
            return orders[order_id]

    def cancel_order(self, order_id):
        with self.lock:
            orders = self._load_json(self.order_file)
            if order_id not in orders:
                raise NotFoundError("Order not found")
            if orders[order_id]["status"] == "SHIPPED":
                raise InvalidStateError("Cannot cancel an order that has already shipped")
            orders[order_id]["status"] = "CANCELLED"
            self._save_json(self.order_file, orders)

            self._emit_event("ORDER_CANCELLED", {"order_id": order_id})
            return orders[order_id]

    def list_orders(self, status=None):
        with self.lock:
            orders = self._load_json(self.order_file)
            if status:
                return [o for o in orders.values() if o["status"] == status]
            return list(orders.values())