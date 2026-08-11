from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from inventory_service.manager import InventoryManager
from inventory_service.exceptions import DuplicateError, NotFoundError, InsufficientStockError, IdempotencyMismatchError

app = FastAPI(title="Inventory Service")
mgr = InventoryManager()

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

class ReserveReq(BaseModel):
    idempotency_key: str
    sku: str
    quantity: int
    warehouse_id: Optional[str] = None

class ReleaseReq(BaseModel):
    idempotency_key: str
    item_id: str
    quantity: int

class CommitReq(BaseModel):
    item_id: str
    quantity: int

@app.post("/warehouses", status_code=201)
def create_warehouse(data: WarehouseCreate):
    try:
        return mgr.create_warehouse(data.warehouse_id, data.name, data.region, data.address)
    except DuplicateError as e:
        raise HTTPException(status_code=409, detail=str(e))

@app.post("/warehouses/{warehouse_id}/items", status_code=201)
def add_item(warehouse_id: str, data: ItemCreate):
    try:
        return mgr.add_item(data.item_id, warehouse_id, data.sku, data.description, data.quantity_on_hand, data.unit_cost)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DuplicateError as e:
        raise HTTPException(status_code=409, detail=str(e))

@app.get("/inventory/{sku}")
def get_inventory(sku: str):
    return mgr.get_stock_by_sku(sku)

@app.post("/reserve")
def reserve_stock(data: ReserveReq):
    try:
        return mgr.reserve_stock(data.idempotency_key, data.sku, data.quantity, data.warehouse_id)
    except InsufficientStockError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IdempotencyMismatchError as e:
        raise HTTPException(status_code=409, detail=str(e))

@app.post("/release")
def release_stock(data: ReleaseReq):
    try:
        return mgr.release_reservation(data.idempotency_key, data.item_id, data.quantity)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/commit")
def commit_stock(data: CommitReq):
    try:
        return mgr.commit_reservation(data.item_id, data.quantity)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/data")
def get_data():
    return mgr.get_all_data()

@app.get("/health")
def health():
    return {"status": "UP", "service": "inventory_service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)