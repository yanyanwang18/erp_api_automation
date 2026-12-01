# mock_server.py
from flask import Flask, request, jsonify
import uuid

app = Flask(__name__)

# --- 内存数据库 (模拟真实数据库) ---
DB_CUSTOMERS = {}
DB_PRODUCTS = {}
DB_ORDERS = {}
DB_INVENTORY_FLOW = []

# --- 初始化一些基础数据 ---
DB_PRODUCTS["SKU_001"] = {"sku": "SKU_001", "name": "测试商品1", "stock": 100}
DB_PRODUCTS["SKU_002"] = {"sku": "SKU_002", "name": "测试商品2", "stock": 5}


# 1. 登录接口
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    if data.get("username") == "admin" and data.get("password") == "123456":
        return jsonify({"code": 200, "message": "success", "data": {"token": "mock-token-12345"}})
    return jsonify({"code": 401, "message": "用户名或密码错误"}), 401


# 2. 新增客户
@app.route('/api/customer', methods=['POST'])
def create_customer():
    data = request.json
    customer_id = str(uuid.uuid4())[:8]
    DB_CUSTOMERS[customer_id] = {"id": customer_id, "name": data.get("name")}
    return jsonify({"code": 200, "message": "success", "data": {"id": customer_id}})


# 3. 新增商品 (用于重置测试数据)
@app.route('/api/product', methods=['POST'])
def create_product():
    data = request.json
    sku = data.get("sku")
    stock = data.get("stock", 100)
    # 强制覆盖，不管存不存在，直接重置库存
    DB_PRODUCTS[sku] = {"sku": sku, "name": f"商品_{sku}", "stock": stock}
    return jsonify({"code": 200, "message": "success"})


# 4. 创建销售订单 (判断库存)
@app.route('/api/sales_order', methods=['POST'])
def create_sales_order():
    data = request.json
    sku = data.get("sku")
    qty = data.get("qty")
    customer_id = data.get("customer_id")

    if sku not in DB_PRODUCTS:
        return jsonify({"code": 400, "message": "商品不存在"})

    if customer_id not in DB_CUSTOMERS:
        return jsonify({"code": 400, "message": "客户不存在"})

    # 核心：判断库存是否充足
    if DB_PRODUCTS[sku]["stock"] < qty:
        return jsonify({"code": 400, "message": "库存不足，无法下单"})

    order_id = str(uuid.uuid4())[:8]
    DB_ORDERS[order_id] = {
        "order_id": order_id,
        "customer_id": customer_id,
        "sku": sku,
        "qty": qty,
        "status": "CREATED"  # 状态: 已创建
    }
    return jsonify({"code": 200, "message": "success", "data": {"order_id": order_id}})


# 5. 生成发货通知单
@app.route('/api/order/<order_id>/delivery_notice', methods=['POST'])
def create_delivery_notice(order_id):
    if order_id not in DB_ORDERS:
        return jsonify({"code": 404, "message": "订单不存在"})

    order = DB_ORDERS[order_id]
    if order["status"] != "CREATED":
        return jsonify({"code": 400, "message": "当前状态不允许下推发货单"})

    order["status"] = "NOTICED"  # 状态: 已通知发货
    return jsonify({"code": 200, "message": "发货通知单创建成功"})


# 6. 生成销售出库单 (扣减库存，生成流水)
@app.route('/api/order/<order_id>/outbound', methods=['POST'])
def create_outbound(order_id):
    if order_id not in DB_ORDERS:
        return jsonify({"code": 404, "message": "订单不存在"})

    order = DB_ORDERS[order_id]
    if order["status"] != "NOTICED":
        return jsonify({"code": 400, "message": "必须先发货通知才能出库"})

    sku = order["sku"]
    qty = order["qty"]

    # 真实扣减库存
    DB_PRODUCTS[sku]["stock"] -= qty

    # 记录库存流水
    flow_id = str(uuid.uuid4())[:8]
    DB_INVENTORY_FLOW.append({
        "flow_id": flow_id,
        "sku": sku,
        "type": "OUTBOUND",
        "qty": -qty,
        "current_stock": DB_PRODUCTS[sku]["stock"]
    })

    order["status"] = "OUTBOUNDED"  # 状态: 已出库
    return jsonify({"code": 200, "message": "出库成功，库存已扣减"})


# 7. (辅助接口) 查询当前库存和流水，用于测试断言
@app.route('/api/inventory/<sku>', methods=['GET'])
def get_inventory(sku):
    if sku not in DB_PRODUCTS:
        return jsonify({"code": 404, "message": "商品不存在"})
    return jsonify({"code": 200, "data": {"stock": DB_PRODUCTS[sku]["stock"]}})


@app.route('/api/inventory_flow', methods=['GET'])
def get_flow():
    return jsonify({"code": 200, "data": DB_INVENTORY_FLOW})


if __name__ == '__main__':
    # 确保端口是 8888，和你 config.py 里一致
    app.run(host='127.0.0.1', port=8888, debug=True)