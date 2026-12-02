"""初始化业务表并写入演示数据（可重复执行）。

用法：
    uv run python -m agent_portfolio.db.seed
    uv run agent-portfolio seed
"""

import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from psycopg.types.json import Jsonb

from agent_portfolio.db.connection import get_connection, query
from agent_portfolio.db.schema import create_schema

RNG_SEED = 42

# (id, name, role, email) —— 与 auth/users.py 的演示账号保持一致
USERS = [
    ("u001", "张三", "customer", "zhangsan@example.com"),
    ("u002", "李四", "customer", "lisi@example.com"),
    ("a001", "分析员小王", "analyst", "analyst@example.com"),
]

# (id, 标题, 品牌, 类目, 价格, 库存, 属性, 描述)
PRODUCTS = [
    ("P001", "氨基酸洁面乳 120ml", "素研", "美妆护肤", 89, 120,
     {"适用肤质": ["油皮", "混合"], "功效": "控油"}, "温和清洁，适合油皮和混合皮日常使用，泡沫细腻不紧绷。"),
    ("P002", "水杨酸控油洁面 150ml", "素研", "美妆护肤", 119, 60,
     {"适用肤质": ["油皮", "痘肌"], "功效": "控油祛痘"}, "含 2% 水杨酸，帮助疏通毛孔，油痘肌适用。"),
    ("P003", "清爽防晒乳 SPF50+", "日光纪", "美妆护肤", 159, 200,
     {"适用肤质": ["油皮", "混合"], "功效": "防晒", "防水": True}, "清爽不油腻的化学防晒，油皮友好，可防水防汗。"),
    ("P004", "物理防晒霜 SPF30", "日光纪", "美妆护肤", 129, 80,
     {"适用肤质": ["敏感肌"], "功效": "防晒"}, "纯物理配方，敏感肌可用，轻微泛白。"),
    ("P005", "玻尿酸保湿精华 30ml", "润本堂", "美妆护肤", 219, 45,
     {"适用肤质": ["干皮", "混合"], "功效": "保湿"}, "多重玻尿酸复配，干燥季节补水首选。"),
    ("P006", "修护面霜 50g", "润本堂", "美妆护肤", 269, 30,
     {"适用肤质": ["干皮", "敏感肌"], "功效": "修护屏障"}, "含神经酰胺，夜间修护皮肤屏障。"),
    ("P007", "控油散粉 8g", "素研", "美妆护肤", 99, 150,
     {"适用肤质": ["油皮"], "功效": "定妆控油"}, "细腻粉质，油皮夏季定妆，持妆 6 小时。"),
    ("P008", "卸妆油 200ml", "润本堂", "美妆护肤", 139, 70,
     {"适用肤质": ["所有"], "功效": "卸妆"}, "遇水乳化的卸妆油，可卸防日晒与彩妆。"),

    ("P009", "65W 氮化镓充电器", "迅充", "数码配件", 149, 300,
     {"接口": "2C1A", "功率": "65W"}, "双口快充，可同时给笔记本和手机供电。"),
    ("P010", "磁吸无线充电宝 10000mAh", "迅充", "数码配件", 199, 180,
     {"容量": "10000mAh", "无线": True}, "支持磁吸无线充电，出门免带线。"),
    ("P011", "Type-C 编织数据线 2m", "迅充", "数码配件", 39, 500,
     {"长度": "2m", "功率": "100W"}, "尼龙编织耐弯折，支持 100W 快充。"),
    ("P012", "降噪蓝牙耳机", "声岛", "数码配件", 499, 90,
     {"类型": "入耳式", "降噪": "主动"}, "主动降噪，通勤地铁可用，续航 30 小时。"),
    ("P013", "开放式运动耳机", "声岛", "数码配件", 399, 70,
     {"类型": "骨传导", "防水": "IPX5"}, "骨传导不入耳，跑步骑行更安全。"),
    ("P014", "机械键盘 87 键", "键客", "数码配件", 359, 40,
     {"轴体": "红轴", "连接": ["有线", "蓝牙"]}, "红轴手感轻，适合长时间码字。"),
    ("P015", "4K 显示器支架", "简装", "数码配件", 259, 55,
     {"承重": "9kg", "调节": "升降旋转"}, "气压升降，支持 32 寸以内显示器。"),

    ("P016", "记忆棉护颈枕", "眠野", "家居日用", 189, 100,
     {"材质": "记忆棉", "高度": "可调"}, "慢回弹记忆棉，缓解颈椎压力。"),
    ("P017", "纯棉四件套 1.8m", "眠野", "家居日用", 399, 80,
     {"材质": "长绒棉", "尺寸": "1.8m 床"}, "60 支长绒棉，亲肤透气，四季可用。"),
    ("P018", "香薰加湿器 300ml", "简装", "家居日用", 129, 120,
     {"容量": "300ml", "功能": "静音"}, "超声波雾化，夜间静音，可加精油。"),
    ("P019", "收纳箱 3 件套", "简装", "家居日用", 89, 200,
     {"材质": "牛津布", "套装": 3}, "可折叠收纳箱，换季整理衣物。"),
    ("P020", "厨房抽拉龙头", "简装", "家居日用", 329, 35,
     {"材质": "304 不锈钢", "安装": "台盆"}, "抽拉式出水，清洗水槽无死角。"),

    ("P021", "宽松棉麻衬衫", "布言", "服饰鞋包", 199, 90,
     {"材质": "棉麻", "版型": "宽松", "尺码": ["S", "M", "L", "XL"]}, "透气棉麻，夏季通勤或休闲都好搭。"),
    ("P022", "高腰直筒牛仔裤", "布言", "服饰鞋包", 259, 70,
     {"材质": "弹力牛仔", "版型": "直筒", "尺码": ["26", "27", "28", "29", "30"]}, "微弹面料，显腿直。"),
    ("P023", "轻量跑步鞋", "疾风", "运动户外", 429, 60,
     {"类型": "缓震", "尺码": ["38", "39", "40", "41", "42", "43"]}, "中底缓震，日常 5~10 公里跑步。"),
    ("P024", "速干运动 T 恤", "疾风", "运动户外", 129, 150,
     {"材质": "聚酯纤维", "功能": "速干"}, "排汗速干，健身与户外都适用。"),
    ("P025", "折叠登山杖", "疾风", "运动户外", 179, 45,
     {"材质": "铝合金", "重量": "260g"}, "五节折叠，收纳仅 35cm。"),

    ("P026", "云南小粒咖啡豆 500g", "山野", "食品饮料", 89, 260,
     {"烘焙度": "中深", "风味": "坚果可可"}, "中深烘焙，手冲意式都合适。"),
    ("P027", "冷萃咖啡液 10 条", "山野", "食品饮料", 69, 300,
     {"类型": "浓缩液", "保质期": "9 个月"}, "冷水速溶，办公室便捷。"),
    ("P028", "每日坚果礼盒 30 包", "山野", "食品饮料", 129, 140,
     {"规格": "25g*30", "口味": "原味"}, "独立小包，混合坚果与果干。"),

    ("P029", "婴儿湿巾 80 抽 x3", "初芽", "母婴用品", 59, 400,
     {"规格": "80 抽", "材质": "无纺布"}, "无香精无酒精，手口可用。"),
    ("P030", "儿童保温杯 400ml", "初芽", "母婴用品", 119, 110,
     {"容量": "400ml", "材质": "316 不锈钢"}, "吸管杯盖，防漏设计，适合 3 岁以上。"),
]

# 20 张订单：状态与下单时间（距今天数）固定，保证可重复
ORDER_PLAN = [
    # (状态, 距今天数, 归属用户)  前 12 单给 u001，后 8 单给 u002
    ("delivered", 2, "u001"),
    ("shipped", 3, "u001"),
    ("delivered", 5, "u001"),
    ("shipped", 6, "u001"),
    ("delivered", 9, "u001"),
    ("delivered", 12, "u001"),
    ("refunding", 8, "u001"),
    ("delivered", 18, "u001"),
    ("paid", 1, "u001"),
    ("delivered", 25, "u001"),
    ("delivered", 33, "u001"),
    ("cancelled", 40, "u001"),
    ("delivered", 4, "u002"),
    ("shipped", 7, "u002"),
    ("refunded", 15, "u002"),
    ("delivered", 21, "u002"),
    ("paid", 2, "u002"),
    ("refunding", 11, "u002"),
    ("delivered", 30, "u002"),
    ("delivered", 45, "u002"),
]

CARRIERS = ["顺丰速运", "中通快递", "京东物流"]
SHIPMENT_STATUS = {
    "shipped": "运输中",
    "delivered": "已签收",
    "refunding": "已签收",
    "refunded": "已签收",
}
TICKET_REASON = {
    "refunding": "商品与描述不符，申请退款",
    "refunded": "尺码不合适，已退货退款",
}
TICKET_STATUS = {"refunding": "pending_approval", "refunded": "approved"}


def _now() -> datetime:
    return datetime.now(UTC)


def seed_users() -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO users (id, name, role, email)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            USERS,
        )
        return cur.rowcount


def seed_products() -> int:
    rows = [
        (pid, title, brand, category, Decimal(str(price)), stock, Jsonb(attrs), desc)
        for pid, title, brand, category, price, stock, attrs, desc in PRODUCTS
    ]
    with get_connection() as conn, conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO products (id, title, brand, category, price, stock, attrs, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            rows,
        )
        return cur.rowcount


def seed_orders() -> tuple[int, int, int, int]:
    """写入订单、订单项、物流、工单，返回各自新增行数。"""
    rng = random.Random(RNG_SEED)
    now = _now()
    products = {pid: price for pid, _, _, _, price, *_ in PRODUCTS}

    order_rows: list[tuple] = []
    item_rows: list[tuple] = []
    shipment_rows: list[tuple] = []
    ticket_rows: list[tuple] = []

    for index, (status, days_ago, user_id) in enumerate(ORDER_PLAN, start=1):
        order_id = f"O{1000 + index}"
        created_at = now - timedelta(days=days_ago, hours=rng.randint(0, 12))

        picked = rng.sample(sorted(products), k=rng.choice([1, 1, 2, 2, 3]))
        total = Decimal("0")
        for line, product_id in enumerate(picked, start=1):
            quantity = rng.choice([1, 1, 1, 2])
            unit_price = Decimal(str(products[product_id]))
            total += unit_price * quantity
            item_rows.append(
                (f"{order_id}-{line}", order_id, product_id, quantity, unit_price)
            )

        shipped_at = delivered_at = None
        if status in {"shipped", "delivered", "refunding", "refunded"}:
            shipped_at = created_at + timedelta(days=1, hours=rng.randint(1, 8))
        if status in {"delivered", "refunding", "refunded"}:
            delivered_at = shipped_at + timedelta(days=rng.randint(2, 4))

        order_rows.append(
            (order_id, user_id, status, total, created_at, shipped_at, delivered_at)
        )

        if status in SHIPMENT_STATUS:
            shipment_rows.append(
                (
                    f"S{1000 + index}",
                    order_id,
                    rng.choice(CARRIERS),
                    f"SF{rng.randint(10**11, 10**12 - 1)}",
                    SHIPMENT_STATUS[status],
                    delivered_at or shipped_at or created_at,
                )
            )

        if status in TICKET_REASON:
            ticket_rows.append(
                (
                    f"T{1000 + index}",
                    user_id,
                    order_id,
                    "refund",
                    TICKET_REASON[status],
                    TICKET_STATUS[status],
                    (created_at + timedelta(days=2)),
                    (created_at + timedelta(days=3)) if status == "refunded" else None,
                )
            )

    with get_connection() as conn, conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO orders (id, user_id, status, total_amount, created_at, shipped_at, delivered_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            order_rows,
        )
        orders_added = cur.rowcount

        cur.executemany(
            """
            INSERT INTO order_items (id, order_id, product_id, quantity, unit_price)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            item_rows,
        )
        items_added = cur.rowcount

        cur.executemany(
            """
            INSERT INTO shipments (id, order_id, carrier, tracking_no, status, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            shipment_rows,
        )
        shipments_added = cur.rowcount

        cur.executemany(
            """
            INSERT INTO tickets (id, user_id, order_id, type, reason, status, created_at, decided_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            ticket_rows,
        )
        tickets_added = cur.rowcount

    return orders_added, items_added, shipments_added, tickets_added


def main() -> None:
    create_schema()
    print(f"用户新增      {seed_users()} 行")
    print(f"商品新增      {seed_products()} 行")
    orders, items, shipments, tickets = seed_orders()
    print(f"订单新增      {orders} 行")
    print(f"订单项新增    {items} 行")
    print(f"物流新增      {shipments} 行")
    print(f"工单新增      {tickets} 行")

    print("\n当前库内总量：")
    for table in ("users", "products", "orders", "order_items", "shipments", "tickets"):
        count = query(f"SELECT count(*) AS c FROM {table}")[0]["c"]
        print(f"  {table:<12} {count}")


if __name__ == "__main__":
    main()
