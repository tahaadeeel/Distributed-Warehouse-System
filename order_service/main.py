from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from order_service.manager import OrderManager
from order_service.exceptions import DuplicateError, NotFoundError, InvalidStateError

app = FastAPI(title="Order Service")
mgr = OrderManager()

class OrderLine(BaseModel):
    sku: str
    quantity: int

class OrderCreate(BaseModel):
    order_id: str
    customer_name: str
    customer_address: str
    lines: List[OrderLine]
    total_amount: float

class StatusUpdate(BaseModel):
    status: str

@app.post("/orders", status_code=201)
def create_order(data: OrderCreate):
    try:
        lines_dict = [l.dict() for l in data.lines]
        return mgr.create_order(data.order_id, data.customer_name, data.customer_address, lines_dict, data.total_amount)
    except DuplicateError as e:
        raise HTTPException(status_code=409, detail=str(e))

@app.get("/orders/{order_id}")
def get_order(order_id: str):
    try:
        return mgr.get_order(order_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/orders")
def list_orders(status: Optional[str] = Query(None)):
    return mgr.list_orders(status)

@app.patch("/orders/{order_id}/status")
def update_status(order_id: str, data: StatusUpdate):
    try:
        return mgr.update_status(order_id, data.status)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/orders/{order_id}/cancel")
def cancel_order(order_id: str):
    try:
        return mgr.cancel_order(order_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateError as e:
        raise HTTPException(status_code=409, detail=str(e))

@app.get("/health")
def health():
    return {"status": "UP", "service": "order_service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)