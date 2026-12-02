# testcases/test_sales_flow.py
import random

import pytest


class TestSalesFlow:

    def test_normal_outbound_flow(self, api_client):
        """正向流程：销售订单 -> 发货通知单 -> 出库单（验证库存扣减）"""

        # 1. 准备基础数据：创建专属客户
        cust_res = api_client.create_customer("测试客户A")
        customer_id = cust_res.json()["data"]["id"]

        # 🚨 杀手锏：每次生成一个绝对随机的全新 SKU，内存里绝对没有它的旧数据！
        sku = f"SKU_FIX_{random.randint(100000, 999999)}"

        # 强制在 Mock 里创建这个新商品，并设定库存为 100
        api_client.request("POST", "/api/product", json={"sku": sku, "stock": 100})

        # 2. 查一下初始库存，断言是 100
        init_stock_res = api_client.request("GET", f"/api/inventory/{sku}")
        assert init_stock_res.json()["code"] == 200, "商品创建失败"
        init_stock = init_stock_res.json()["data"]["stock"]
        assert init_stock == 100, f"库存准备失败，当前为: {init_stock}"

        # 3. 创建销售订单 (数量 10)
        order_res = api_client.create_sales_order(customer_id, sku, qty=10)
        assert order_res.json()["code"] == 200, order_res.text
        order_id = order_res.json()["data"]["order_id"]

        # 4. 生成发货通知单
        notice_res = api_client.create_delivery_notice(order_id)
        assert notice_res.json()["code"] == 200, notice_res.text

        # 5. 生成销售出库单
        outbound_res = api_client.create_outbound(order_id)
        assert outbound_res.json()["code"] == 200, outbound_res.text

        # 6. 验证库存是否成功扣减到 90
        final_stock_res = api_client.request("GET", f"/api/inventory/{sku}")
        final_stock = final_stock_res.json()["data"]["stock"]
        assert final_stock == 90, f"库存扣减异常，期望 90，实际 {final_stock}"

    def test_outbound_insufficient_stock(self, api_client):
        """异常流程：库存不足，无法出库"""
        # 1. 必须先真实创建一个客户，拿到真实的 customer_id
        cust_res = api_client.create_customer("库存不足测试客户")
        real_customer_id = cust_res.json()["data"]["id"]

        # 2. 🚨 核心修改：每次生成一个绝对全新的随机 SKU
        random_sku = f"SKU_ERR_{random.randint(10000, 99999)}"

        # 给这个全新的 SKU 设置库存为 5
        api_client.request("POST", "/api/product", json={"sku": random_sku, "stock": 5})

        # 3. 尝试下单 10 个（使用真实客户ID 和 随机 SKU）
        order_res = api_client.create_sales_order(real_customer_id, random_sku, qty=10)

        # 4. 断言：接口应该拦截，报“库存不足”错误
        assert order_res.json()["code"] == 400
        assert "库存不足" in order_res.json()["message"]

    def test_outbound_wrong_status(self, api_client):
        """异常场景：未发货通知，直接强行出库应被拦截"""
        sku = f"SKU_STATUS_{random.randint(10000, 99999)}"
        api_client.request("POST", "/api/product", json={"sku": sku, "stock": 100})
        cust = api_client.create_customer("状态测试客户").json()["data"]["id"]

        # 创建订单，但【不】生成发货通知单
        order_id = api_client.create_sales_order(cust, sku, qty=5).json()["data"]["order_id"]

        # 直接调用出库接口，期望被拦截
        res = api_client.create_outbound(order_id)
        assert res.json()["code"] == 400
        assert "必须先发货通知才能出库" in res.json()["message"]

    def test_inventory_flow_record(self, api_client):
        """数据校验：出库后，检查库存流水是否正确记录"""
        sku = f"SKU_FLOW_{random.randint(10000, 99999)}"
        api_client.request("POST", "/api/product", json={"sku": sku, "stock": 100})
        cust = api_client.create_customer("流水测试客户").json()["data"]["id"]

        # 走完正向流程
        order_id = api_client.create_sales_order(cust, sku, qty=10).json()["data"]["order_id"]
        api_client.create_delivery_notice(order_id)
        api_client.create_outbound(order_id)

        # 查询流水接口，断言新增了出库记录
        flows = api_client.request("GET", "/api/inventory_flow").json()["data"]
        latest_flow = flows[-1]
        assert latest_flow["sku"] == sku
        assert latest_flow["type"] == "OUTBOUND"
        assert latest_flow["qty"] == -10