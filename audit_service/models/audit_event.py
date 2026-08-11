import uuid
from datetime import datetime

class AuditEvent:
    def __init__(self, source_service, event_type, payload, event_id=None, timestamp=None):
        self.event_id = event_id or str(uuid.uuid4())
        self.source_service = source_service
        self.event_type = event_type
        self.payload = payload
        self.timestamp = timestamp or datetime.now().isoformat()

    def to_dict(self):
        return {
            "event_id": self.event_id,
            "source_service": self.source_service,
            "event_type": self.event_type,
            "payload": self.payload,
            "timestamp": self.timestamp
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)