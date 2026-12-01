# api/client.py
import requests
from config.config import BASE_URL


class ApiClient:
    def __init__(self):
        self.session = requests.Session()
        self.base_url = BASE_URL
        self.headers = {"Content-Type": "application/json"}
        # 这里可以设置全局超时
        self.timeout = 10

    def request(self, method, path, **kwargs):
        url = f"{self.base_url}{path}"
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", self.headers)

        # 发送请求
        response = self.session.request(method, url, **kwargs)

        # 简单的日志打印，方便排查
        print(f"\n[{method}] {url} -> Status: {response.status_code}")
        return response