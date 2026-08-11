from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
from fulfillment_service.manager import FulfillmentManager
from fulfillment_service.exceptions import NotFoundError, InvalidStateError, SagaExecutionError, CircuitBreakerOpenException

app = FastAPI(title="Fulfillment Service")
mgr = FulfillmentManager()

class OrderLine(BaseModel):
    sku: str
    quantity: int

class StartSagaReq(BaseModel):
    order_id: str
    customer_address: str
    lines: List[OrderLine]

@app.post("/sagas", status_code=201)
def start_saga(data: StartSagaReq):
    try:
        lines_dict = [l.dict() for l in data.lines]
        return mgr.execute_saga(data.order_id, data.customer_address, lines_dict)
    except CircuitBreakerOpenException as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Saga execution failed and was compensated: {str(e)}")

@app.get("/sagas/order/{order_id}")
def get_saga_by_order(order_id: str):
    try:
        return mgr.get_saga_by_order(order_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/sagas/{saga_id}/retry")
def retry_saga(saga_id: str):
    try:
        return mgr.retry_saga(saga_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateError as e:
        raise HTTPException(status_code=409, detail=str(e))

@app.get("/circuit-breakers")
def get_breakers():
    return mgr.get_circuit_breaker_states()

@app.get("/health")
def health():
    return {"status": "UP", "service": "fulfillment_service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)