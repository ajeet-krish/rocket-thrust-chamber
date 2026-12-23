# Phase 2 SU2 CFD validation tables

## Gate summary

| Gate | Result | Status |
|---|---|---|
| Mass conservation (Euler design/under/over, RANS design) | max imbalance 0.410 percent (threshold 0.5 percent) | PASS |
| 1D choked mass flow | 1D 5.2304 kg/s, Euler design 5.2006 kg/s (-0.57 percent) | PASS |
| Isentropic axial comparison | throat M -0.56 percent mass flux; exit M -0.92 percent, exit p +2.53 percent | PASS_REPORTED |
| Off-design trend | thrust under/design/over = 14021 / 13526 / 13032 N; delta matches pressure term within 0.00 / 0.00 percent | PASS |
| Throat h_g vs modified Bartz | CFD 8777, Bartz 14051 W/m2K, diff -37.5 percent (target +/-20 percent) | REPORTED_OUTSIDE_TARGET |
| RANS wall resolution | throat y+ 1.53, max y+ 3.74 | PASS |
| Euler grid sensitivity (140x32 vs 240x72) | mass +0.06 percent, thrust -0.01 percent, exit p -0.05 percent | PASS |

## Design-point Euler vs 1D isentropic

| s (mm) | M CFD | M 1D | dM | p CFD (bar) | p/Pc CFD | p/Pc 1D | dp | T CFD (K) | T 1D (K) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | 0.189 | 0.190 | -0.59% | 29.3972 | 0.9799 | 0.9797 | +0.02% | 3541 | 3541 |
| 100.0 | 0.189 | 0.190 | -0.59% | 29.3971 | 0.9799 | 0.9797 | +0.02% | 3541 | 3541 |
| 200.0 | 0.189 | 0.190 | -0.59% | 29.3971 | 0.9799 | 0.9797 | +0.02% | 3541 | 3541 |
| 300.0 | 0.191 | 0.190 | +0.40% | 29.3888 | 0.9796 | 0.9797 | -0.00% | 3541 | 3541 |
| 340.0 | 0.438 | 0.405 | +8.17% | 26.9341 | 0.8978 | 0.9114 | -1.49% | 3503 | 3510 |
| 366.8 | 0.999 | 1.000 | -0.14% | 17.3276 | 0.5776 | 0.5764 | +0.20% | 3317 | 3318 |
| 380.0 | 1.495 | 1.609 | -7.06% | 8.8472 | 0.2949 | 0.2576 | +14.46% | 3064 | 3005 |
| 400.0 | 1.957 | 2.020 | -3.14% | 4.2664 | 0.1422 | 0.1292 | +10.07% | 2799 | 2761 |
| 420.0 | 2.237 | 2.275 | -1.67% | 2.5931 | 0.0864 | 0.0806 | +7.18% | 2629 | 2606 |
| 440.0 | 2.427 | 2.457 | -1.19% | 1.7927 | 0.0598 | 0.0567 | +5.35% | 2513 | 2496 |
| 460.0 | 2.564 | 2.591 | -1.01% | 1.3557 | 0.0452 | 0.0435 | +3.97% | 2431 | 2415 |
| 475.0 | 2.641 | 2.666 | -0.94% | 1.1552 | 0.0385 | 0.0373 | +3.12% | 2386 | 2371 |
| 488.1 | 2.690 | 2.715 | -0.92% | 1.0388 | 0.0346 | 0.0338 | +2.53% | 2357 | 2342 |

## RANS wall heat-flux and heat-transfer coefficient

| s (mm) | q_w (MW/m2) | T_aw (K) | h_g CFD (W/m2K) | h_g Bartz (W/m2K) | y+ |
|---:|---:|---:|---:|---:|---:|
| 0.0 | 116.34 | 3549 | 42319 | 5013 | 3.74 |
| 99.7 | 13.54 | 3549 | 4925 | 5013 | 0.89 |
| 199.3 | 12.03 | 3549 | 4376 | 5013 | 0.85 |
| 299.0 | 9.88 | 3549 | 3594 | 5014 | 0.69 |
| 340.1 | 19.48 | 3548 | 7091 | 9320 | 1.23 |
| 366.5 | 24.15 | 3520 | 8880 | 13984 | 1.53 |
| 380.4 | 11.89 | 3478 | 4440 | 10414 | 0.83 |
| 399.3 | 10.38 | 3469 | 3890 | 7215 | 0.82 |
| 420.1 | 8.51 | 3457 | 3204 | 5265 | 0.77 |
| 441.3 | 7.09 | 3448 | 2677 | 4107 | 0.72 |
| 459.0 | 6.32 | 3442 | 2391 | 3490 | 0.70 |
| 474.1 | 5.99 | 3440 | 2269 | 3132 | 0.69 |
| 488.1 | 6.40 | 3439 | 2425 | 2907 | 0.76 |

## Modified Bartz constants used

- formula: h_g = (0.026/D_t^0.2)*(mu^0.2*cp/Pr^0.6)*(Pc/cstar)^0.8*(D_t/r_c)^0.1*(A_t/A)^0.9*sigma
- sigma: [0.5*(Tw/T0)*(1+(gamma-1)/2*M^2)+0.5]^-0.68 * [1+(gamma-1)/2*M^2]^-0.12
- D_t_mm: 62.61
- r_c_mm: 46.957
- Tw_K: 800.0
- Pr: 0.72
- cp_J_kgK: 2898.857
- mu_model: 1.0e-4*(T/3000)^0.7 Pa.s
- cstar_m_s: 1765.886
- recovery_factor: r = Pr^(1/3) = 0.8963
- h_g_definition: h_g = q_w / (T_aw - T_w), T_aw = T_e*(1 + r*(gamma-1)/2*M_e^2)
- T_e_M_e_source: Euler design wall-node (inviscid core) interpolated at each RANS wall station

## RANS mesh check

- throat h_g: coarse 160x56 9433 W/m2K, fine 200x80 8777 W/m2K, difference -6.95 percent
- throat y+: coarse 5.44, fine 1.53
- mass imbalance: coarse 0.053 percent, fine 0.410 percent

## Off-design summary

| Case | p_back (Pa) | p_exit (Pa) | M_exit | Thrust (N) | Isp (s) |
|---|---:|---:|---:|---:|---:|
| under | 70900 | 103884 | 2.690 | 14020.8 | 274.91 |
| design | 101325 | 103884 | 2.690 | 13526.1 | 265.22 |
| over | 131700 | 103884 | 2.690 | 13032.3 | 255.53 |

