# testcases/conftest.py
import random

import pytest
from api.erp_api import ErpApi
from config.config import USERNAME, PASSWORD
from utils.db_util import DbUtil


@pytest.fixture(scope="session")
def api_client():
    client = ErpApi()
    client.login(USERNAME, PASSWORD)
    return client


@pytest.fixture
def init_erp_data(api_client):
    # 1. 建客户
    cust_res = api_client.create_customer("自动化专属客户")
    customer_id = cust_res.json()["data"]["id"]

    # 2. 🚨 随机生成 SKU，保证每次跑都是全新商品，绝对没有历史 90 的数据
    sku = f"SKU_AUTO_{random.randint(10000, 99999)}"
    print(f"\n创建测试商品: {sku}")

    # 3. 初始化库存
    api_client.request("POST", "/api/product", json={"sku": sku, "stock": 100})

    yield {"customer_id": customer_id, "sku": sku}

    # 4. 清理
    DbUtil.execute_sql(f"UPDATE inventory SET stock = 100 WHERE sku = '{sku}'", sku=sku)