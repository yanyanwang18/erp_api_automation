# api/erp_api.py
from api.client import ApiClient


class ErpApi(ApiClient):

    def login(self, username, password):
        """登录获取 token (假设 ERP 是这种登录方式)"""
        payload = {"username": username, "password": password}
        res = self.request("POST", "/api/login", json=payload)
        # 假设响应结构是 {"code": 200, "data": {"token": "xxx"}}
        token = res.json().get("data", {}).get("token")
        if token:
            self.headers["Authorization"] = f"Bearer {token}"
        return res

    def create_customer(self, name):
        """新增客户"""
        return self.request("POST", "/api/customer", json={"name": name})

    def create_product(self, sku, stock_qty=100):
        """新增商品并设置初始库存 (用于准备测试数据)"""
        return self.request("POST", "/api/product", json={"sku": sku, "stock": stock_qty})

    def create_sales_order(self, customer_id, sku, qty):
       """创建销售订单 (判断库存是否充足)"""
       payload = {"customer_id": customer_id, "sku": sku, "qty": qty}
       return self.request("POST", "/api/sales_order", json=payload)

    def create_delivery_notice(self, order_id):
        """生成发货通知单"""
        return self.request("POST", f"/api/order/{order_id}/delivery_notice")

    def create_outbound(self, order_id):
        """生成销售出库单 (扣减库存)"""
        return self.request("POST", f"/api/order/{order_id}/outbound")