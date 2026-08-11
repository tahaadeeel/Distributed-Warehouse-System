class ShipmentRoute:
    def __init__(self, route_id, saga_id, warehouse_id, destination_address, estimated_distance, estimated_cost, status="SCHEDULED"):
        self.route_id = route_id
        self.saga_id = saga_id
        self.warehouse_id = warehouse_id
        self.destination_address = destination_address
        self.estimated_distance = estimated_distance
        self.estimated_cost = estimated_cost
        self.status = status

    def to_dict(self):
        return {
            "route_id": self.route_id,
            "saga_id": self.saga_id,
            "warehouse_id": self.warehouse_id,
            "destination_address": self.destination_address,
            "estimated_distance": self.estimated_distance,
            "estimated_cost": self.estimated_cost,
            "status": self.status
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)