import sys

with open('/tmp/avbook_dump.sql', 'r', encoding='utf-8') as f:
    dump = f.read()

dump = dump.replace('CREATE DATABASE', '-- CREATE DATABASE')
dump = dump.replace('USE `avbook`', '-- USe `avbook`')
dump= dump.replace('CREATE TABLE `', 'CREATE TABLE IN NOT EXISTS `')

outpath = '/mnt/d/avbook-python/avbook.sql'
with open(outpath, 'w', encoding='utf-8') as f:
    f.write(dump)

print('avbook.sql written:', len(dump), 'bytes')