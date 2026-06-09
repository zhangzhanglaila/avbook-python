#!/bin/bash
cd /app
python -u crawl_record_stars.py > /tmp/crawl_avmoo2.log 2>&1 &
echo "PID=$!"
