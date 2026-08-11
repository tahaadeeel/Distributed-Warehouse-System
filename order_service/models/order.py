from datetime import datetime

class Order:
    def __init__(self, order_id, customer_name, customer_address, lines, status="PENDING", created_at=None, total_amount=0.0):
        self.order_id = order_id
        self.customer_name = customer_name
        self.customer_address = customer_address
        self.lines = lines
        self.status = status
        self.created_at = created_at or datetime.now().isoformat()
        self.total_amount = total_amount

    def to_dict(self):
        return {
            "order_id": self.order_id,
            "customer_name": self.customer_name,
            "customer_address": self.customer_address,
            "lines": self.lines,
            "status": self.status,
            "created_at": self.created_at,
            "total_amount": self.total_amount
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)