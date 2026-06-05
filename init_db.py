from app.database import engine, Base
from app.models import (
    AvmooMovie, AvmooStar, AvmooDirector, AvmooStudio,
    AvmooLabel, AvmooSeries, AvmooGenre,
    JavbusMovie, JavbusMagnet,
    JavlibMovie, Crawler404,
)

print("正在创建数据库表...")
Base.metadata.create_all(bind=engine)
print("数据库表创建完成！")
print()
print("已创建的表：")
for table in Base.metadata.sorted_tables:
    print(f"  - {table.name}")
