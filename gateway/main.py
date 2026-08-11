from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from gateway.router import GatewayRouter

app = FastAPI(title="API Gateway")
router = GatewayRouter()

class WarehouseCreate(BaseModel):
    warehouse_id: str
    name: str
    region: str
    address: str

class ItemCreate(BaseModel):
    item_id: str
    sku: str
    description: str
    quantity_on_hand: int
    unit_cost: float

class OrderLine(BaseModel):
    sku: str
    quantity: int

class OrderCreate(BaseModel):
    order_id: str
    customer_name: str
    customer_address: str
    lines: List[OrderLine]
    total_amount: float

@app.post("/warehouses", status_code=201)
def create_warehouse(data: WarehouseCreate):
    return router.forward("inventory", "POST", "/warehouses", data.dict())

@app.post("/warehouses/{id}/items", status_code=201)
def add_item(id: str, data: ItemCreate):
    return router.forward("inventory", "POST", f"/warehouses/{id}/items", data.dict())

@app.get("/inventory/{sku}")
def get_inventory(sku: str):
    return router.forward("inventory", "GET", f"/inventory/{sku}")

@app.post("/orders", status_code=201)
def place_order(data: OrderCreate):
    order_res = router.forward("order", "POST", "/orders", data.dict())
    
    saga_payload = {
        "order_id": data.order_id,
        "customer_address": data.customer_address,
        "lines": [l.dict() for l in data.lines]
    }
    
    try:
        saga_res = router.forward("fulfillment", "POST", "/sagas", saga_payload)
        return {"order": order_res, "saga": saga_res}
    except Exception as e:
        return {"order": order_res, "saga_error": str(e)}

@app.get("/orders/{id}")
def get_full_order_status(id: str):
    order = router.forward("order", "GET", f"/orders/{id}")
    try:
        saga = router.forward("fulfillment", "GET", f"/sagas/order/{id}")
    except Exception:
        saga = None
    try:
        history = router.forward("audit", "GET", f"/events/order/{id}")
    except Exception:
        history = []

    return {"order": order, "saga": saga, "audit_history": history}

@app.post("/orders/{id}/cancel")
def cancel_order(id: str):
    return router.forward("order", "POST", f"/orders/{id}/cancel")

@app.post("/sagas/{id}/retry")
def retry_saga(id: str):
    return router.forward("fulfillment", "POST", f"/sagas/{id}/retry")

@app.get("/orders/{id}/history")
def get_order_history(id: str):
    return router.forward("audit", "GET", f"/events/order/{id}")

@app.get("/report")
def get_report():
    inv_data = router.forward("inventory", "GET", "/data")
    orders = router.forward("order", "GET", "/orders")
    breakers = router.forward("fulfillment", "GET", "/circuit-breakers")

    payload = {
        "inventory_data": inv_data,
        "orders": orders,
        "breaker_states": breakers
    }
    return router.forward("audit", "POST", "/report", payload)

@app.get("/health")
def get_health():
    services = ["inventory", "order", "fulfillment", "audit"]
    health_status = {}
    for s in services:
        try:
            health_status[s] = router.forward(s, "GET", "/health")
        except Exception as e:
            health_status[s] = {"status": "DOWN", "error": str(e)}
    return health_status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)