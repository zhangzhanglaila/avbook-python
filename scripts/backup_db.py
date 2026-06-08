import subprocess
import os
import datetime

# 1. Dump database
result = subprocess.run(
    ["docker", "exec", "avbook-python-mysql-1", "mysqldump", "-u", "root", "-pavbook123",
     "--databases", "avbook", "--single-transaction", "--routines", "--triggers"],
    capture_output=True, timeout=120
)

if result.returncode != 0:
    print("mysqldump failed")
    exit(1)

dump = result.stdout.decode('utf-8')
dump = dump.replace("CREATE DATABASE", "-- CREATE DATABASE")
dump = dump.replace("USE `avbook`", "-- USE `avbook`")
dump = dump.replace("CREATE TABLE `", "CREATE TABLE IF NOT EXISTS `")

fpath = r"D:\avbook-python\avbook.sql"
with open(fpath, 'w', encoding='utf-8') as f:
    f.write(dump)

# 2. Git commit if changed
os.chdir(r"D:\avbook-python")
status = subprocess.run(["git", "status", "--porcelain", "avbook.sql"],
                        capture_output=True, text=True, timeout=15)
if "avbook.sql" not in status.stdout:
    print("No changes to avbook.sql")
    exit(0)

subprocess.run(["git", "add", "avbook.sql"], timeout=15)
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
subprocess.run(["git", "commit", "-m", f"data: auto backup avbook.sql ({now})"],
               capture_output=True, timeout=15)
print(f"Done: avbook.sql backed up at {now}")
