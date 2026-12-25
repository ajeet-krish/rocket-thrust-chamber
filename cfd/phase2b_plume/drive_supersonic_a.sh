#!/bin/zsh
# Phase 2B supersonic-ascent test, Part A: axisymmetric Euler reference.
# Actual executed sequence (2026-12-24):
#   a1a  1st order  CFL 1.0   500 iters  (from init/supersonic_euler.csv)
#   a1b  1st order  CFL 3.0  1000 iters  (from a1a)
#   a1c  1st order  CFL 8.0  1500 iters  FAILED: linear solver capped at 30 iters,
#                                          rms[Rho] rose from -2.18 to +9.0 by iter 1070; stopped
#   a2a  2nd order  CFL 2.0  1500 iters  (from a1b, skipping a1c)
#   a2b  2nd order  CFL 2.0  3500 iters  (from a2a; CFL 5.0 not attempted after the CFL 8 divergence)
cd /Users/ajeet/Projects/CAD/rocket-thrust-chamber
P=.venv/bin/python
$P cfd/phase2b_plume/run_supersonic.py --part euler --name a1a --order 1 --cfl 1.0 --iters 500 --outfreq 100 --restart-ascii init/supersonic_euler.csv || exit 1
$P cfd/phase2b_plume/run_supersonic.py --part euler --name a1b --order 1 --cfl 3.0 --iters 1000 --outfreq 250 --restart-from a1a || exit 1
$P cfd/phase2b_plume/run_supersonic.py --part euler --name a1c --order 1 --cfl 8.0 --iters 1500 --outfreq 250 --restart-from a1b
$P cfd/phase2b_plume/run_supersonic.py --part euler --name a2a --order 2 --cfl 2.0 --iters 1500 --outfreq 250 --restart-from a1b || exit 1
$P cfd/phase2b_plume/run_supersonic.py --part euler --name a2b --order 2 --cfl 2.0 --iters 3500 --outfreq 250 --restart-from a2a
