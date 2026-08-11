class InventoryItem:
    def __init__(self, item_id, warehouse_id, sku, description, quantity_on_hand, quantity_reserved, unit_cost):
        self.item_id = item_id
        self.warehouse_id = warehouse_id
        self.sku = sku
        self.description = description
        self.quantity_on_hand = quantity_on_hand
        self.quantity_reserved = quantity_reserved
        self.unit_cost = unit_cost

    def to_dict(self):
        return {
            "item_id": self.item_id,
            "warehouse_id": self.warehouse_id,
            "sku": self.sku,
            "description": self.description,
            "quantity_on_hand": self.quantity_on_hand,
            "quantity_reserved": self.quantity_reserved,
            "unit_cost": self.unit_cost
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)