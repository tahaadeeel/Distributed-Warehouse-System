import os
import json
import tempfile
import threading
from shared.http_client import HttpClient
from inventory_service.exceptions import DuplicateError, NotFoundError, InsufficientStockError, IdempotencyMismatchError
from inventory_service.models.warehouse import Warehouse
from inventory_service.models.inventory_item import InventoryItem

class InventoryManager:
    def __init__(self, data_dir="inventory_service/data"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.lock = threading.Lock()
        self.wh_file = os.path.join(self.data_dir, "warehouses.json")
        self.item_file = os.path.join(self.data_dir, "items.json")
        self.idem_file = os.path.join(self.data_dir, "idempotency.json")
        self.http_client = HttpClient()
        self.audit_url = "http://127.0.0.1:8004/events"

        for path in [self.wh_file, self.item_file, self.idem_file]:
            if not os.path.exists(path):
                self._save_json(path, {})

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
                "source_service": "inventory_service",
                "event_type": event_type,
                "payload": payload
            })
        except Exception:
            pass

    def create_warehouse(self, warehouse_id, name, region, address):
        with self.lock:
            warehouses = self._load_json(self.wh_file)
            if warehouse_id in warehouses:
                raise DuplicateError("Warehouse ID already exists")
            wh = Warehouse(warehouse_id, name, region, address)
            warehouses[warehouse_id] = wh.to_dict()
            self._save_json(self.wh_file, warehouses)
            return wh.to_dict()

    def add_item(self, item_id, warehouse_id, sku, description, quantity_on_hand, unit_cost):
        with self.lock:
            warehouses = self._load_json(self.wh_file)
            if warehouse_id not in warehouses:
                raise NotFoundError("Warehouse not found")
            items = self._load_json(self.item_file)
            if item_id in items:
                raise DuplicateError("Item ID already exists")

            item = InventoryItem(item_id, warehouse_id, sku, description, quantity_on_hand, 0, unit_cost)
            items[item_id] = item.to_dict()
            warehouses[warehouse_id]["item_ids"].append(item_id)

            self._save_json(self.item_file, items)
            self._save_json(self.wh_file, warehouses)
            return item.to_dict()

    def get_stock_by_sku(self, sku):
        with self.lock:
            items = self._load_json(self.item_file)
            matching = [i for i in items.values() if i["sku"] == sku]
            total_available = sum(i["quantity_on_hand"] - i["quantity_reserved"] for i in matching)
            return {"sku": sku, "total_available": total_available, "allocations": matching}

    def reserve_stock(self, idempotency_key, sku, quantity, warehouse_id=None):
        with self.lock:
            idem = self._load_json(self.idem_file)
            if idempotency_key in idem:
                cached = idem[idempotency_key]
                if cached["sku"] != sku or cached["quantity"] != quantity:
                    raise IdempotencyMismatchError("Idempotency key reused with different payload")
                return cached["result"]

            items = self._load_json(self.item_file)
            eligible = []
            for item in items.values():
                if item["sku"] == sku:
                    if warehouse_id and item["warehouse_id"] != warehouse_id:
                        continue
                    avail = item["quantity_on_hand"] - item["quantity_reserved"]
                    if avail >= quantity:
                        eligible.append(item)

            if not eligible:
                raise InsufficientStockError(f"Insufficient available stock for SKU {sku}")

            target = eligible[0]
            target["quantity_reserved"] += quantity
            items[target["item_id"]] = target
            self._save_json(self.item_file, items)

            res = {"status": "RESERVED", "item_id": target["item_id"], "warehouse_id": target["warehouse_id"], "quantity": quantity}
            idem[idempotency_key] = {"sku": sku, "quantity": quantity, "result": res}
            self._save_json(self.idem_file, idem)

            self._emit_event("STOCK_RESERVED", res)
            return res

    def release_reservation(self, idempotency_key, item_id, quantity):
        with self.lock:
            idem = self._load_json(self.idem_file)
            if idempotency_key in idem:
                return idem[idempotency_key]["result"]

            items = self._load_json(self.item_file)
            if item_id not in items:
                raise NotFoundError("Item not found")

            target = items[item_id]
            target["quantity_reserved"] = max(0, target["quantity_reserved"] - quantity)
            items[item_id] = target
            self._save_json(self.item_file, items)

            res = {"status": "RELEASED", "item_id": item_id, "quantity": quantity}
            idem[idempotency_key] = {"result": res}
            self._save_json(self.idem_file, idem)

            self._emit_event("STOCK_RELEASED", res)
            return res

    def commit_reservation(self, item_id, quantity):
        with self.lock:
            items = self._load_json(self.item_file)
            if item_id not in items:
                raise NotFoundError("Item not found")
            target = items[item_id]
            target["quantity_reserved"] = max(0, target["quantity_reserved"] - quantity)
            target["quantity_on_hand"] = max(0, target["quantity_on_hand"] - quantity)
            items[item_id] = target
            self._save_json(self.item_file, items)

            res = {"status": "COMMITTED", "item_id": item_id, "quantity": quantity}
            self._emit_event("STOCK_COMMITTED", res)
            return res

    def get_all_data(self):
        with self.lock:
            return {
                "warehouses": self._load_json(self.wh_file),
                "items": self._load_json(self.item_file)
            }