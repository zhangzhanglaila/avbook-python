import sys

input_path = "/mnt/d/avbook-python/avbook_dump.sql"
output_path = "/mnt/d/avbook-python/avbook.sql"

with open(input_path, "r") as f:
    dump = f.read()

dump = dump.replace("CREATE DATABASE", "-- CREATE DATABASE")
bt = chr(96)
dump = dump.replace("USE " + bt + "avbook" + bt, "-- USE " + bt + "avbook" + bt)
dump = dump.replace("CREATE TABLE " + bt, "CREATE TABLE IF NOT EXISTS " + bt)

with open(output_path, "w", encoding="utf-8") as f:
    f.write(dump)

print("Written %d bytes to avbook.sql" % len(dump))
