#!/bin/zsh
cd /Users/ajeet/Projects/CAD/rocket-thrust-chamber
P=.venv/bin/python
$P cfd/phase2b_plume/run.py --case sealevel --name s1a --order 1 --cfl 1.0 --iters 500 --outfreq 100 --restart-ascii init/sealevel_init.csv --conv-method ROE --entropy-fix 0.08 --cfl-red-turb 0.2 || exit 1
$P cfd/phase2b_plume/run.py --case sealevel --name s1b --order 1 --cfl 3.0 --iters 1000 --outfreq 250 --restart-from s1a --conv-method ROE --entropy-fix 0.08 --cfl-red-turb 0.2 || exit 1
$P cfd/phase2b_plume/run.py --case sealevel --name s1c --order 1 --cfl 5.0 --iters 3500 --outfreq 250 --restart-from s1b --conv-method ROE --entropy-fix 0.08 --cfl-red-turb 0.2
