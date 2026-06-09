import subprocess
import os
import datetime

DOCKER = "/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"
PROJ_DIR = "/mnt/d/avbook-python"

# 1. Dump database
result = subprocess.run(
    [DOCKER, "exec", "avbook-python-mysql-1", "mysqldump", "-u", "root", "-pavbook123",
     "--databases", "avbook", "--single-transaction", "--routines", "--triggers"],
    capture_output=True, timeout=120
)

if result.returncode != 0:
    print("mysqldump failed:", result.stderr.decode())
    exit(1)

dump = result.stdout.decode("utf-8")
dump = dump.replace("CREATE DATABASE", "-- CREATE DATABASE")
dump = dump.replace("USE ", "-- USE ")
dump = dump.replace("CREATE TABLE ")

fpath = os.path.join(PROJ_DIR, "avbook.sql")
with open(fpath, "w", encoding="utf-8") as f:
    f.write(dump)

size = os.path.getsize(fpath)
print(f"Dump written to avbook.sql ({size} bytes)")

# 2. Git commit if changed
os.chdir(PROJ_DIR)
status = subprocess.run(["git", "status", "--porcelain", "avbook.sql"],
                        capture_output=True, text=True, timeout=15)
if "avbook.sql" not in status.stdout:
    print("No changes to avbook.sql")
    exit(0)

subprocess.run(["git", "add", "avbook.sql"], timeout=15)
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
commit_result = subprocess.run(["git", "commit", "-m", f"data: auto backup avbook.sql ({now})"],
               capture_output=True, text=True, timeout=15)
print(commit_result.stdout.strip())
print(f"Done: avbook.sql backed up and committed at {now}")
