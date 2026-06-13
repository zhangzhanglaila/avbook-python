import subprocess
import sys
import os
import datetime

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
    subprocess.run(["git", "commit", "-m", f"data: bulk catchup ({now})"],
                  capture_output=True, timeout=15)
    subprocess.run(["git", "-c", "http.proxy=http://127.0.0.1:7897", "-c", "https.proxy=http://127.0.0.1:7897",
                    "push", "origin", "main"],
                  capture_output=True, timeout=30)
    print(f"备份完成: {now}")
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
