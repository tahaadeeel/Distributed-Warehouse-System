from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
from audit_service.manager import AuditManager

app = FastAPI(title="Audit Service")
mgr = AuditManager()

class EventReq(BaseModel):
    source_service: str
    event_type: str
    payload: Dict[str, Any]

class ReportReq(BaseModel):
    inventory_data: Dict[str, Any]
    orders: list
    breaker_states: Dict[str, Any]

@app.post("/events", status_code=201)
def record_event(data: EventReq):
    return mgr.record_event(data.source_service, data.event_type, data.payload)

@app.get("/events/order/{order_id}")
def query_by_order(order_id: str):
    return mgr.query_by_order(order_id)

@app.get("/events/saga/{saga_id}")
def query_by_saga(saga_id: str):
    return mgr.query_by_saga(saga_id)

@app.get("/dlq")
def get_dlq():
    return mgr.get_dlq()

@app.post("/report")
def generate_report(data: ReportReq):
    return mgr.generate_report(data.inventory_data, data.orders, data.breaker_states)

@app.get("/health")
def health():
    return {"status": "UP", "service": "audit_service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)