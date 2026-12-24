#!/bin/zsh
cd /Users/ajeet/Projects/CAD/rocket-thrust-chamber
P=.venv/bin/python
COMMON="--conv-method ROE --entropy-fix 0.08 --cfl-red-turb 0.2 --limiter VAN_ALBADA_EDGE"
$P cfd/phase2b_plume/run.py --case sealevel --name s2a --order 2 --cfl 2.0 --iters 2000 --outfreq 250 --restart-from s1c ${=COMMON} || exit 1
$P cfd/phase2b_plume/run.py --case sealevel --name s2b --order 2 --cfl 5.0 --iters 5000 --outfreq 500 --restart-from s2a ${=COMMON} || exit 1
$P cfd/phase2b_plume/run.py --case sealevel --name s2c --order 2 --cfl 5.0 --iters 8000 --outfreq 250 --restart-from s2b ${=COMMON}
