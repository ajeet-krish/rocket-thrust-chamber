#!/bin/zsh
# usage: drive.sh CASE  -- rev3 RANS SA stage 1 (first-order startup flush)
C=$1
cd /Users/ajeet/Projects/CAD/rocket-thrust-chamber
P=.venv/bin/python
$P cfd/phase2b_plume/init.py --case $C > /dev/null || exit 1
$P cfd/phase2b_plume/run.py --case $C --name a1 --order 1 --cfl 0.5 --iters 300 --outfreq 100 --restart-ascii init/${C}_init.csv || exit 1
$P cfd/phase2b_plume/run.py --case $C --name a2 --order 1 --cfl 1.0 --iters 300 --outfreq 100 --restart-from a1 || exit 1
$P cfd/phase2b_plume/run.py --case $C --name a3 --order 1 --cfl 2.0 --iters 300 --outfreq 100 --restart-from a2 || exit 1
$P cfd/phase2b_plume/run.py --case $C --name a4 --order 1 --cfl 5.0 --iters 1500 --outfreq 200 --restart-from a3
