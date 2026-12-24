#!/bin/zsh
# usage: drive2.sh CASE  -- rev3 RANS SA stage 2 (second-order polish)
C=$1
cd /Users/ajeet/Projects/CAD/rocket-thrust-chamber
P=.venv/bin/python
$P cfd/phase2b_plume/run.py --case $C --name b1 --order 2 --cfl 1.5 --iters 2000 --outfreq 250 --restart-ascii runs/${C}/a4/restart_a4.csv --limiter 0.10 --cfl-adapt || exit 1
