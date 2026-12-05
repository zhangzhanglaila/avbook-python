import subprocess
import os
from datetime import datetime

result = subprocess.run(
    ['docker.exe', 'exec', 'avbook-python-mysql-1', 'mysqldump', '-u', 'root', '-pavbook123',
     '--databases', 'avbook', '--single-transaction', '--routines', '--triggers'],
    capture_output=True, timeout=120
)

if result.returncode != 0:
    print('mysqldump failed:', result.stderr.decode())
    exit(1)

dump = result.stdout.decode('utf-8')
dump = dump.replace('CREATE DATABASE', '-- CREATE DATABASE')
bt = chr(96)
dump = dump.replace('USE ' + bt + 'avbook' + bt, '-- USE ' + bt + 'avbook' + bt)
dump = dump.replace('CREATE TABLE ' + bt, 'CREATE TABLE IF NOT EXISTS ' + bt)

fpath = '/mnt/d/avbook-python/avbook.sql'
with open(fpath, 'w', encoding='utf-8') as f:
    f.write(dump)

print(f'Written avbook.sql ({len(dump)} bytes)')

os.chdir('/mnt/d/avbook-python')
status = subprocess.run(['git', 'status', '--porcelain', 'avbook.sql'],
                        capture_output=True, text=True, timeout=15)
if 'avbook.sql' not in status.stdout:
    print('No changes to avbook.sql')
    exit(0)

subprocess.run(['git', 'add', 'avbook.sql'], timeout=15)
now = datetime.now().strftime('%Y-%m-%d %H:%M')
subprocess.run(['git', 'commit', '-m', f'data: auto backup avbook.sql ({now})'],
               capture_output=True, timeout=15)
print(f'Done: avbook.sql backed up and committed at {now}')
