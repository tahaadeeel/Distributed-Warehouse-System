class Warehouse:
    def __init__(self, warehouse_id, name, region, address, item_ids=None):
        self.warehouse_id = warehouse_id
        self.name = name
        self.region = region
        self.address = address
        self.item_ids = item_ids or []

    def to_dict(self):
        return {
            "warehouse_id": self.warehouse_id,
            "name": self.name,
            "region": self.region,
            "address": self.address,
            "item_ids": self.item_ids
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)