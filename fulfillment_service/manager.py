import os
import json
import uuid
import tempfile
import threading
from datetime import datetime
from shared.http_client import HttpClient
from fulfillment_service.circuit_breaker import CircuitBreaker
from fulfillment_service.exceptions import NotFoundError, InvalidStateError, SagaExecutionError
from fulfillment_service.models.saga import FulfillmentSaga
from fulfillment_service.models.shipment_route import ShipmentRoute

class FulfillmentManager:
    def __init__(self, data_dir="fulfillment_service/data"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.lock = threading.Lock()
        self.saga_file = os.path.join(self.data_dir, "sagas.json")
        self.route_file = os.path.join(self.data_dir, "routes.json")

        self.http_client = HttpClient()
        self.inventory_breaker = CircuitBreaker()
        self.order_breaker = CircuitBreaker()

        self.inventory_url = "http://127.0.0.1:8001"
        self.order_url = "http://127.0.0.1:8002"
        self.audit_url = "http://127.0.0.1:8004/events"

        for path in [self.saga_file, self.route_file]:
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
                "source_service": "fulfillment_service",
                "event_type": event_type,
                "payload": payload
            })
        except Exception:
            pass

    def get_saga_by_order(self, order_id):
        with self.lock:
            sagas = self._load_json(self.saga_file)
            for s in sagas.values():
                if s["order_id"] == order_id:
                    return s
            raise NotFoundError("Saga not found for this order")

    def execute_saga(self, order_id, customer_address, lines):
        saga_id = str(uuid.uuid4())
        saga = FulfillmentSaga(saga_id, order_id, step="RESERVING_STOCK", status="STARTED")
        
        with self.lock:
            sagas = self._load_json(self.saga_file)
            sagas[saga_id] = saga.to_dict()
            self._save_json(self.saga_file, sagas)

        self._emit_event("SAGA_STARTED", saga.to_dict())

        try:
            self.order_breaker.call(
                self.http_client.patch,
                f"{self.order_url}/orders/{order_id}/status",
                json={"status": "FULFILLING"}
            )

            assigned_warehouse = None
            for idx, line in enumerate(lines):
                idem_key = f"saga-{saga_id}-line-{idx}"
                payload = {
                    "idempotency_key": idem_key,
                    "sku": line["sku"],
                    "quantity": line["quantity"]
                }
                res = self.inventory_breaker.call(
                    self.http_client.post,
                    f"{self.inventory_url}/reserve",
                    json=payload
                )

                if res.status_code != 200:
                    raise SagaExecutionError(f"Failed stock reservation for SKU {line['sku']}")

                res_data = res.json()
                assigned_warehouse = res_data["warehouse_id"]
                saga.completed_steps.append({
                    "action": "RESERVE",
                    "item_id": res_data["item_id"],
                    "quantity": line["quantity"],
                    "idem_key": idem_key
                })

            saga.step = "ASSIGNING_WAREHOUSE"
            self._emit_event("SAGA_STEP_TRANSITION", saga.to_dict())

            saga.step = "SCHEDULING_ROUTE"
            route_id = str(uuid.uuid4())
            route = ShipmentRoute(route_id, saga_id, assigned_warehouse, customer_address, 15.5, 25.0)
            
            with self.lock:
                routes = self._load_json(self.route_file)
                routes[route_id] = route.to_dict()
                self._save_json(self.route_file, routes)

            saga.completed_steps.append({"action": "SCHEDULE_ROUTE", "route_id": route_id})
            saga.step = "COMPLETED"
            saga.status = "COMPLETED"
            saga.completed_at = datetime.now().isoformat()

            with self.lock:
                sagas = self._load_json(self.saga_file)
                sagas[saga_id] = saga.to_dict()
                self._save_json(self.saga_file, sagas)

            self.order_breaker.call(
                self.http_client.patch,
                f"{self.order_url}/orders/{order_id}/status",
                json={"status": "CONFIRMED"}
            )
            self._emit_event("SAGA_COMPLETED", saga.to_dict())
            return saga.to_dict()

        except Exception as e:
            self._compensate_saga(saga)
            raise e

    def _compensate_saga(self, saga):
        saga.step = "COMPENSATING"
        saga.status = "FAILED"
        self._emit_event("SAGA_COMPENSATING", saga.to_dict())

        for step in reversed(saga.completed_steps):
            if step["action"] == "RESERVE":
                comp_key = f"comp-{step['idem_key']}"
                try:
                    self.inventory_breaker.call(
                        self.http_client.post,
                        f"{self.inventory_url}/release",
                        json={"idempotency_key": comp_key, "item_id": step["item_id"], "quantity": step["quantity"]}
                    )
                except Exception:
                    pass

        saga.completed_at = datetime.now().isoformat()
        with self.lock:
            sagas = self._load_json(self.saga_file)
            sagas[saga.saga_id] = saga.to_dict()
            self._save_json(self.saga_file, sagas)

        try:
            self.order_breaker.call(
                self.http_client.patch,
                f"{self.order_url}/orders/{saga.order_id}/status",
                json={"status": "FAILED"}
            )
        except Exception:
            pass

        self._emit_event("SAGA_FAILED", saga.to_dict())

    def retry_saga(self, saga_id):
        with self.lock:
            sagas = self._load_json(self.saga_file)
            if saga_id not in sagas:
                raise NotFoundError("Saga not found")
            s_data = sagas[saga_id]
            if s_data["status"] != "FAILED":
                raise InvalidStateError("Can only retry a FAILED saga")

        res = self.order_breaker.call(self.http_client.get, f"{self.order_url}/orders/{s_data['order_id']}")
        order_data = res.json()
        return self.execute_saga(order_data["order_id"], order_data["customer_address"], order_data["lines"])

    def get_circuit_breaker_states(self):
        return {
            "inventory_service": self.inventory_breaker.state,
            "order_service": self.order_breaker.state
        }