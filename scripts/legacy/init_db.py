import sys
from sqlalchemy import text
from app.database import engine, Base
from app.models import (
    AvmooMovie, AvmooStar, AvmooDirector, AvmooStudio,
    AvmooLabel, AvmooSeries, AvmooGenre,
    JavbusMovie, JavbusMagnet,
    JavlibMovie, JavbusStar, JavlibGenre, Crawler404,
)

reset = "--reset" in sys.argv

# 设置数据库默认字符集
with engine.connect() as conn:
    conn.execute(text("ALTER DATABASE avbook CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
    conn.commit()

if reset:
    print("正在删除所有数据表...")
    Base.metadata.drop_all(bind=engine)
    print("所有表已删除！")

print("正在创建数据库表...")
# 创建表后统一修改字符集
Base.metadata.create_all(bind=engine)

# 确保所有表使用 utf8mb4
with engine.connect() as conn:
    for table in Base.metadata.sorted_tables:
        conn.execute(text(f"ALTER TABLE {table.name} CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
    conn.commit()

print("数据库表创建完成！")
print()
print("已创建的表：")
for table in Base.metadata.sorted_tables:
    print(f"  - {table.name}")

if reset:
    print()
    print("⚠️  已重置所有表结构，旧数据已清除。")
    print("   请运行爬虫重新采集数据。")
