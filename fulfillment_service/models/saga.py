from datetime import datetime

class FulfillmentSaga:
    def __init__(self, saga_id, order_id, step="RESERVING_STOCK", status="STARTED", completed_steps=None, started_at=None, completed_at=None):
        self.saga_id = saga_id
        self.order_id = order_id
        self.step = step
        self.status = status
        self.completed_steps = completed_steps or []
        self.started_at = started_at or datetime.now().isoformat()
        self.completed_at = completed_at

    def to_dict(self):
        return {
            "saga_id": self.saga_id,
            "order_id": self.order_id,
            "step": self.step,
            "status": self.status,
            "completed_steps": self.completed_steps,
            "started_at": self.started_at,
            "completed_at": self.completed_at
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)