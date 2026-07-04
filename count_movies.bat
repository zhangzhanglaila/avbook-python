@echo off
docker exec avbook-python-mysql-1 mysql -u root -pavbook123 -D avbook -N -B -e "SELECT COUNT(1) FROM avbook_avmoo_movie;"
