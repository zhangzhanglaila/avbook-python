import subprocess
import sys
import os
import datetime

def get_movie_count():
    """获取当前影片数量"""
    result = subprocess.run(
        ["docker", "exec", "avbook-python-mysql-1", "mysql", "-u", "root", "-pavbook123",
         "avbook", "-e", "SELECT COUNT(*) FROM avbook_avmoo_movie;", "-N", "--batch"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode == 0:
        return int(result.stdout.strip())
    return 0

def get_magnet_count():
    """获取当前磁力数量"""
    result = subprocess.run(
        ["docker", "exec", "avbook-python-mysql-1", "mysql", "-u", "root", "-pavbook123",
         "avbook", "-e", "SELECT COUNT(*) FROM avbook_javbus_magnet;", "-N", "--batch"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode == 0:
        return int(result.stdout.strip())
    return 0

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
    """备份数据库"""
    print(f"\n{'='*50}")
    print("开始备份数据库...")
    print('='*50)
    
    result = subprocess.run(
        ["docker", "exec", "avbook-python-mysql-1", "mysqldump", 
         "-u", "root", "-pavbook123",
         "--databases", "avbook", "--single-transaction", "--routines", "--triggers"],
        capture_output=True, timeout=120
    )
    
    if result.returncode != 0:
        print("mysqldump 失败")
        return False
    
    dump = result.stdout.decode('utf-8')
    dump = dump.replace("CREATE DATABASE", "-- CREATE DATABASE")
    dump = dump.replace("USE `avbook`", "-- USE `avbook`")
    dump = dump.replace("CREATE TABLE `", "CREATE TABLE IF NOT EXISTS `")
    
    fpath = r"D:\avbook-python\avbook.sql"
    with open(fpath, 'w', encoding='utf-8') as f:
        f.write(dump)
    
    os.chdir(r"D:\avbook-python")
    status = subprocess.run(["git", "status", "--porcelain"],
                           capture_output=True, text=True, timeout=15)
    if not status.stdout.strip():
        print("无变更，跳过 commit")
        return True

    subprocess.run(["git", "add", "-A"], timeout=15)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    subprocess.run(["git", "commit", "-m", f"data: auto backup ({now})"],
                  capture_output=True, timeout=15)
    subprocess.run(["git", "-c", "http.proxy=http://127.0.0.1:7897", "-c", "https.proxy=http://127.0.0.1:7897",
                    "push", "origin", "main"],
                  capture_output=True, timeout=30)
    print(f"备份完成: {now}")
    return True

def main():
    print("="*60)
    print(f"AVBook 智能爬虫+备份 - {datetime.datetime.now()}")
    print("="*60)
    
    # 记录爬取前的数量
    movies_before = get_movie_count()
    magnets_before = get_magnet_count()
    print(f"\n爬取前: 影片 {movies_before}, 磁力 {magnets_before}")
    
    # 1. 运行 javbus_avmoo 补充磁力
    run_crawler("javbus_avmoo", max_count=100)
    
    # 2. 运行 avmoo 爬取新影片
    run_crawler("avmoo", max_count=50)
    
    # 爬取后的数量
    movies_after = get_movie_count()
    magnets_after = get_magnet_count()
    print(f"\n爬取后: 影片 {movies_after}, 磁力 {magnets_after}")
    
    # 计算新增数量
    new_movies = movies_after - movies_before
    new_magnets = magnets_after - magnets_before
    print(f"\n新增: 影片 {new_movies}, 磁力 {new_magnets}")
    
    # 只有爬到新数据才备份
    if new_movies > 0 or new_magnets >= 100:
        print("\n✓ 检测到新数据，开始备份...")
        backup_database()
    else:
        print("\n✗ 无新数据，跳过备份")
    
    print("\n" + "="*60)
    print("任务完成!")
    print("="*60)

if __name__ == "__main__":
    main()
