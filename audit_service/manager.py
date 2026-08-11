import os
import json
import tempfile
import threading
from datetime import datetime
from audit_service.models.audit_event import AuditEvent

class AuditManager:
    def __init__(self, data_dir="audit_service/data"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.lock = threading.Lock()
        self.event_file = os.path.join(self.data_dir, "events.json")
        self.dlq_file = os.path.join(self.data_dir, "dlq.json")

        for path in [self.event_file, self.dlq_file]:
            if not os.path.exists(path):
                self._save_json(path, [])

    def _load_json(self, path):
        with open(path, 'r') as f:
            return json.load(f)

    def _save_json(self, path, data):
        dir_name = os.path.dirname(path)
        fd, temp_path = tempfile.mkstemp(dir=dir_name)
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=4)
        os.replace(temp_path, path)

    def record_event(self, source_service, event_type, payload):
        with self.lock:
            events = self._load_json(self.event_file)
            event = AuditEvent(source_service, event_type, payload)
            events.append(event.to_dict())
            self._save_json(self.event_file, events)
            return event.to_dict()

    def add_to_dlq(self, payload, reason):
        with self.lock:
            dlq = self._load_json(self.dlq_file)
            entry = {"timestamp": datetime.now().isoformat(), "payload": payload, "reason": reason}
            dlq.append(entry)
            self._save_json(self.dlq_file, dlq)
            return entry

    def get_dlq(self):
        with self.lock:
            return self._load_json(self.dlq_file)

    def query_by_order(self, order_id):
        with self.lock:
            events = self._load_json(self.event_file)
            matched = []
            for e in events:
                p = e.get("payload", {})
                if p.get("order_id") == order_id or p.get("payload", {}).get("order_id") == order_id:
                    matched.append(e)
            return matched

    def query_by_saga(self, saga_id):
        with self.lock:
            events = self._load_json(self.event_file)
            return [e for e in events if e.get("payload", {}).get("saga_id") == saga_id]

    def generate_report(self, inventory_data, order_list, breaker_states):
        with self.lock:
            events = self._load_json(self.event_file)

        total_wh = len(inventory_data.get("warehouses", {}))
        total_skus = len(inventory_data.get("items", {}))
        total_inv_value = sum(i["quantity_on_hand"] * i["unit_cost"] for i in inventory_data.get("items", {}).values())

        report_lines = [
            "Distributed Smart Warehouse Facility Report",
            f"Generated At: {datetime.now().isoformat()}",
            "-" * 50,
            f"Total Warehouses Tracked: {total_wh}",
            f"Total SKUs Tracked: {total_skus}",
            f"Total Inventory Value On Hand: ${total_inv_value:.2f}",
            f"Total Events Recorded: {len(events)}",
            f"Circuit Breaker States: {json.dumps(breaker_states)}"
        ]

        report_content = "\n".join(report_lines)
        with open("facility_report.txt", "w") as f:
            f.write(report_content)

        return {"report": report_content, "generated_at": datetime.now().isoformat()}