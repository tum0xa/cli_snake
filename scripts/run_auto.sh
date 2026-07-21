#!/usr/bin/env bash
cd "$(dirname "$0")/.."
exec python3 prototype_cli.py --demo --loop --ticks 200 --fps 8 --loop-delay 1 --random-seed
