#!/bin/zsh
# usage: drive2.sh CASE  -- stage 2 second-order polish
C=$1
cd /Users/ajeet/Projects/CAD/rocket-thrust-chamber
P=.venv/bin/python
$P cfd/phase2b_plume/run.py --case $C --name b1 --order 2 --cfl 1.5 --iters 2500 --outfreq 100 --restart-from a4 --limiter 0.05 || exit 1
