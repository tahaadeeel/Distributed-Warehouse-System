import time
import requests

class HttpClient:
    def __init__(self, retries=3, backoff_factor=0.2):
        self.retries = retries
        self.backoff_factor = backoff_factor

    def request(self, method, url, **kwargs):
        last_exception = None
        for attempt in range(self.retries):
            try:
                response = requests.request(method, url, timeout=3.0, **kwargs)
                if response.status_code >= 500:
                    time.sleep(self.backoff_factor * (2 ** attempt))
                    continue
                return response
            except requests.RequestException as e:
                last_exception = e
                time.sleep(self.backoff_factor * (2 ** attempt))
        if last_exception:
            raise last_exception
        raise requests.RequestException(f"Failed to call {url} after {self.retries} attempts")

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def patch(self, url, **kwargs):
        return self.request("PATCH", url, **kwargs)