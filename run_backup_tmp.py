import subprocess, os, datetime, sys

DOCKER = "/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"
REPO = "/mnt/d/avbook-python"

print("Starting mysqldump...")
result = subprocess.run(
    [DOCKER, "exec", "avbook-python-mysql-1", "mysqldump", "-u", "root",
     "-p" + "avbook" + "123",
     "--databases", "avbook", "--single-transaction", "--routines", "--triggers"],
    capture_output=True, timeout=120
)

if result.returncode != 0:
    print("mysqldump failed:", result.stderr.decode("utf-8", errors="replace")[:200])
    sys.exit(1)

dump = result.stdout.decode("utf-8")
print("Raw dump: {} chars".format(len(dump)))

dump = dump.replace("CREATE DATABASE", "-- CREATE DATABASE")

backtick = chr(96)
use_stmt = "USE " + backtick + "avbook" + backtick
dump = dump.replace(use_stmt, "-- " + use_stmt)

ct_prefix = "CREATE TABLE " + backtick
ct_new_prefix = "CREATE TABLE IF NOT EXISTS " + backtick
dump = dump.replace(ct_prefix, ct_new_prefix)

fpath = os.path.join(REPO, "avbook.sql")
with open(fpath, "w", encoding="utf-8") as f:
    f.write(dump)

lines = dump.count(chr(10))
print("Dump written: {} lines, {} chars".format(lines, len(dump)))

os.chdir(REPO)
status = subprocess.run(["git", "status", "--porcelain", "avbook.sql"],
                        capture_output=True, text=True, timeout=15)
if "avbook.sql" not in status.stdout:
    print("No changes to avbook.sql")
    sys.exit(0)

subprocess.run(["git", "add", "avbook.sql"], timeout=15)
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
msg = "data: auto backup avbook.sql ({})".format(now)
r = subprocess.run(["git", "commit", "-m", msg],
               capture_output=True, text=True, timeout=15)
if r.stdout:
    print(r.stdout.strip())
else:
    print("committed")
print("Done: avbook.sql backed up at {}".format(now))
