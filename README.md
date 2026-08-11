# Distributed Smart Warehouse System

## Overview

This project is a microservices-based Python backend designed to manage a network of independent warehouses. Instead of a single monolithic application, the system is split into four independent services and one API gateway. Each service runs in its own process, exposes its own REST API, and manages its own data using atomic JSON file writes.

The project demonstrates advanced distributed system concepts like the Saga pattern for distributed transactions, circuit breakers for fault tolerance, and an event-driven audit bus. Everything is built from standard Python libraries and FastAPI, without relying on external message brokers or managed databases.

## Architecture

The system consists of five separate processes:

* **API Gateway (Port 8000):** The single entry point for all client requests. It routes traffic to the appropriate backend service and handles rate limiting.
* **Inventory Service (Port 8001):** Manages warehouses and stock levels. Handles stock reservations, commits, and releases.
* **Order Service (Port 8002):** Manages customer orders and tracks their current status.
* **Fulfillment Service (Port 8003):** Orchestrates the fulfillment process using the Saga pattern. Reserves stock, assigns a warehouse, and schedules a shipment route.
* **Audit Service (Port 8004):** A passive event listener that maintains an append-only log of every state change across the system for tracking, dead-letter queuing, and reporting.

## Core Concepts

* **No Shared State:** Services do not share databases or import business logic from each other. Communication happens strictly over HTTP.
* **Saga Pattern:** Fulfillment is handled as a multi-step transaction. If any step fails (e.g., stock is unavailable), the system automatically runs compensating actions to undo previous successful steps.
* **Circuit Breakers:** Inter-service HTTP calls use custom circuit breakers to prevent cascading failures if a downstream service goes offline.
* **Idempotency:** State-mutating requests (like reserving stock) require an idempotency key to prevent double-reserving during network retries.

## How to Run Locally

### Prerequisites

Ensure you have Python 3.10 or higher installed.

### 1. Setup the Environment

Open your terminal in the project root directory and run:

```bash
python -m venv venv

# Windows
.\venv\Scripts\activate

# Mac/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Start the Microservices

Because these are independent microservices, you must start each one in its own terminal window.

Open five separate terminals. In every terminal, activate your virtual environment, then run the corresponding command:

**Terminal 1:**

```bash
uvicorn inventory_service.main:app --port 8001
```

**Terminal 2:**

```bash
uvicorn order_service.main:app --port 8002
```

**Terminal 3:**

```bash
uvicorn fulfillment_service.main:app --port 8003
```

**Terminal 4:**

```bash
uvicorn audit_service.main:app --port 8004
```

**Terminal 5:**

```bash
uvicorn gateway.main:app --port 8000
```

### 3. Using Docker (Alternative)

If you have Docker Desktop installed, you can skip the manual setup and start the entire system with one command:

```bash
docker compose up --build
```

## Interacting with the System

Once all services are running, navigate to the API Gateway's interactive documentation in your web browser:

`http://127.0.0.1:8000/docs`

From here, you can execute API calls to create warehouses, add inventory, place orders, and generate facility reports. The gateway will route your requests to the correct backend services and return the aggregated responses.

## Running Tests

The project includes an automated test suite verifying the Saga compensation logic, circuit breaker states, and idempotency constraints. To run the tests, activate your virtual environment and execute:

```bash
pytest
```
