# utils/db_util.py
import requests
from config.config import BASE_URL


class DbUtil:
    """
    企业级做法：这里应该用 pymysql 连接真实数据库。
    目前为了配合 Mock 服务，我们用 requests 模拟 SQL 执行。
    以后接入真实数据库，只需替换这个方法的实现即可，测试用例完全不用改。
    """

    @staticmethod
    def execute_sql(sql_statement, sku=None):
        print(f"\n[DB Teardown] 执行 SQL: {sql_statement}")

        # 真实企业里，这里应该是: cursor.execute(sql_statement)
        # 这里我们取巧，直接调用 Mock 的接口把数据重置
        if sql_statement.startswith("UPDATE inventory"):
            payload = {"sku": sku, "stock": 100}
            requests.post(f"{BASE_URL}/api/product", json=payload)