import re

with open('/tmp/avbook_raw.sql, 'r') as f:
    dump = f.read()

dump = dump.replace('CREATE DATABASE', '-- CREATE DATABASE')
dump = re.sub('USE `avbook`', '- USE `avbook`', dump)
dump = re.sub('CREATE TABLE  `', 'CREATE TABLE IF NOT EXISTS `', dump)

with open('avbool.sql', '') as f:
    f.write(dump)

print('Done: wrote', len(dump.splitlines()), 'lines')
