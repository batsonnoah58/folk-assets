#!/bin/bash
cd "$HOME/qsh" || exit 1
for s in coffee-shelf rent-vs-prices dollar-vs-cuts reserves-at-the-fed; do
  python3 render.py "$s.json" >> /tmp/rall.log 2>&1
  echo "DONE $s rc=$?" >> /tmp/rall.log
done
echo END >> /tmp/rall.log
