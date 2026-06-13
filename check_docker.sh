#!/bin/bash
DOCKER="/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"
echo "Checking Docker Desktop..."
for i in 1
2
3
4
5
6
7
8
9
10
11
12
13
14
15
16
17
18
19
20
21
22
23
24
25
26
27
28
29
30; do
  info=/bin/bash: line 1: "": command not found
  if echo "" | grep -q "Server Version"; then
    echo "Docker ready after ~0s"
    "" ps
    exit 0
  fi
  echo "  attempt  - not ready yet..."
  sleep 3
done
echo "Docker Desktop did not start in time"
exit 1
