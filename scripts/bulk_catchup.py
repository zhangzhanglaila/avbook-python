import subprocess
import sys
import os
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.db_dump import backup_to  # noqa: E402

def run_crawler(crawler_type, max_count=10):
    """运行指定爬虫"""
    print(f"\n{'='*50}")
    print(f"开始运行爬虫: {crawler_type} (max={max_count})")
    print('='*50)
    
    result = subprocess.run(
        ["docker", "exec", "-e", "PYTHONUNBUFFERED=1", 
         "avbook-python-app-1", "python", "-u", "-m", "app.crawlers.cli", 
         crawler_type, "--max", str(max_count)],
        capture_output=False,
        timeout=7200  # 2小时超时
    )
    
    if result.returncode != 0:
        print(f"爬虫 {crawler_type} 执行失败")
        return False
    return True

def backup_database():
    """备份数据库到 backups/（该目录不入库，避免 SQL 撑爆仓库）"""
    print(f"\n{'='*50}")
    print("开始备份数据库...")
    print('='*50)

    try:
        path = backup_to()
    except Exception as exc:
        print(f"备份失败: {exc}")
        return False

    print(f"备份完成: {path}")
    return True

def main():
    print("="*60)
    print(f"AVBook 大批量补充任务 - {datetime.datetime.now()}")
    print("="*60)
    print("\n目标: 补充所有缺失的 JavBus 磁力链接")
    print("预计运行时间: 2-4 小时\n")
    
    # 1. 大批量运行 javbus_avmoo 补充磁力
    print("\n[1/2] 补充 JavBus 磁力链接 (max 500)...")
    if not run_crawler("javbus_avmoo", max_count=500):
        print("警告: javbus_avmoo 爬虫失败")
    
    # 2. 运行 avmoo 爬取新影片
    print("\n[2/2] 爬取新 AVMOO 影片 (max 100)...")
    if not run_crawler("avmoo", max_count=100):
        print("警告: avmoo 爬虫失败")
    
    # 3. 备份数据库
    print("\n[3/3] 备份数据库...")
    backup_database()
    
    print("\n" + "="*60)
    print("大批量补充任务完成!")
    print("="*60)

if __name__ == "__main__":
    main()
