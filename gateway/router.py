import time
from fastapi import HTTPException
from shared.http_client import HttpClient

class TokenBucketRateLimiter:
    def __init__(self, capacity=10, fill_rate=1.0):
        self.capacity = capacity
        self.fill_rate = fill_rate
        self.tokens = capacity
        self.last_fill = time.time()

    def allow_request(self):
        now = time.time()
        delta = now - self.last_fill
        self.tokens = min(self.capacity, self.tokens + delta * self.fill_rate)
        self.last_fill = now

        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False

class ServiceRegistry:
    def __init__(self):
        self.services = {
            "inventory": "http://127.0.0.1:8001",
            "order": "http://127.0.0.1:8002",
            "fulfillment": "http://127.0.0.1:8003",
            "audit": "http://127.0.0.1:8004"
        }

    def get_url(self, name):
        return self.services.get(name)

class GatewayRouter:
    def __init__(self):
        self.client = HttpClient()
        self.registry = ServiceRegistry()
        self.limiter = TokenBucketRateLimiter(capacity=20, fill_rate=5.0)

    def check_rate_limit(self):
        if not self.limiter.allow_request():
            raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again later.")

    def forward(self, service_name, method, path, json_data=None):
        self.check_rate_limit()
        base_url = self.registry.get_url(service_name)
        url = f"{base_url}{path}"
        try:
            res = self.client.request(method, url, json=json_data)
            if res.status_code >= 400:
                raise HTTPException(status_code=res.status_code, detail=res.json().get("detail", res.text))
            return res.json()
        except HTTPException as e:
            raise e
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"Downstream service {service_name} unreachable: {str(e)}")