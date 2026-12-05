import subprocess
import sys
import os
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.db_dump import backup_to  # noqa: E402

def get_counts():
    """获取当前数据量"""
    result = subprocess.run(
        ["docker", "exec", "avbook-python-mysql-1", "mysql", "-u", "root", "-pavbook123",
         "avbook", "-e", 
         "SELECT (SELECT COUNT(*) FROM avbook_avmoo_movie), (SELECT COUNT(*) FROM avbook_javbus_magnet);",
         "-N", "--batch"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode == 0:
        data = result.stdout.strip().split('\t')
        return int(data[0]), int(data[1])
    return 0, 0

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
        timeout=3600
    )
    
    if result.returncode != 0:
        print(f"爬虫 {crawler_type} 执行失败")
        return False
    return True

def backup_database():
    """备份数据库到 backups/（该目录不入库）"""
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
    print(f"AVBook 爬虫+备份 - {datetime.datetime.now()}")
    print("="*60)
    
    # 记录爬取前的数量
    movies_before, magnets_before = get_counts()
    print(f"\n爬取前: AVMOO 影片 {movies_before}, 磁力 {magnets_before}")
    
    # 1. 运行 javbus_avmoo 爬虫（补充磁力）
    run_crawler("javbus_avmoo", max_count=100)
    
    # 2. 运行 AVMOO 爬虫（新影片）
    run_crawler("avmoo", max_count=50)
    
    # 爬取后的数量
    movies_after, magnets_after = get_counts()
    new_movies = movies_after - movies_before
    new_magnets = magnets_after - magnets_before
    print(f"\n爬取后: AVMOO 影片 {movies_after}, 磁力 {magnets_after}")
    print(f"新增: 影片 {new_movies}, 磁力 {new_magnets}")
    
    # 有新数据才备份
    if new_movies > 0 or new_magnets > 0:
        print("\n✓ 检测到新数据，开始备份...")
        backup_database()
    else:
        print("\n✗ 无新数据，跳过备份")
    
    print("\n" + "="*60)
    print("任务完成!")
    print("="*60)

if __name__ == "__main__":
    main()
