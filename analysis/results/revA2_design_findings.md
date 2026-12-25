# Rev A.2 hardware findings ledger

Status: initialized from confirmed Phase 2 hot-gas CFD and Phase 3 regeneratively cooled CHT results for locked TCA Rev A.1. Phase 4 structural, proof-pressure, joint/lug and modal findings are reserved below. No Phase 4 work has been started.

## Phase 2 findings carried into Rev A.2

| ID | Phase | Metric vs limit | Root cause | Proposed Rev A.2 design fix |
|---|---|---|---|---|
| P2-01 | Phase 2 hot-gas CFD | Clamped RANS integrated wall heat load 2,082 kW vs 1,000 to 1,600 kW screening range; exceeds upper bound by 30 percent | High chamber heat flux at 30 bar over the long barrel, convergent and bell wetted area | Increase coolant-side wetted area and heat-transfer coefficient in the barrel and convergent section; revisit fuel-side flow split or total coolant flow; keep the 2,082 kW load as the nominal environment |
| P2-02 | Phase 2 hot-gas CFD | Fine RANS throat h_g 8,882 W/m2K vs modified Bartz 14,051 W/m2K, -36.8 percent outside the +/-20 percent comparison target | Boundary-layer history, SST mixing, near-wall model and empirical Bartz sigma factor | Carry the modified Bartz conservative envelope for Rev A.2 thermal sizing and add a separate hot-fire or higher-fidelity boundary-layer validation action; do not credit the lower RANS h_g without test evidence |
| P2-03 | Phase 2 hot-gas CFD | Modified Bartz conservative integrated load 2,502 kW vs 2,082 kW clamped RANS | Correlation envelope uncertainty at the throat and bell | Design the Rev A.2 cooling circuit for the 2,502 kW conservative load and report both RANS and Bartz cases |

Non-hardware Phase 2/2B modeling findings retained for traceability: the fine RANS density residual floor is flagged with a 0.145-decade final-1000 ripple while throat h_g and Q_total remain stable; the Phase 2B external plume study is marked partial because the steady centerline shock-cell pattern has not stabilized. These are model limitations, not hardware defects.

## Phase 3 findings (patched curvature and Norris rough-wall sensitivity)

| ID | Phase | Metric vs limit | Root cause | Proposed Rev A.2 design fix |
|---|---|---|---|---|
| P3-01 | Phase 3 1D and 3D CHT | Peak hot-gas wall temperature 1,232 K RANS and 1,394 K Bartz in 1D; 3D fine-mesh throat-region peaks 1,167 K RANS and 1,333 K Bartz; target <= 800 K and hard limit <= 900 K, both fail | High gas-side heat flux combined with limited coolant-side h_c and thin 1 mm hot wall; convergent corner and throat are local hot-wall drivers | Redesign barrel, convergent and throat cooling channels for larger wetted perimeter and lower wall heat flux; increase coolant mass flux or channel count; review hot-wall thickness and GRCop-42 conductivity/fin effectiveness; carry the Bartz case as the sizing basis |
| P3-02 | Phase 3 1D and 3D CHT | Uncooled 10 mm head-end copper wall peak 1,820 K RANS and 1,604 K Bartz in 3D; target <= 800 K and hard limit <= 900 K, both fail | No coolant passage exists over s = 0 to 10 mm in the locked Rev A.1 head wall | Add head-end cooling in Rev A.2: extend coolant passages to s = 0 or add an impingement/annular cooling gallery behind the 10 mm head wall, with a thinner copper thermal path and a dedicated head-wall thermal check |
| P3-03 | Phase 3 1D CHT | Coolant-side wall peak T_wc 1,177 K RANS and 1,328 K Bartz vs 700 K and 750 K coking screening limits, both fail | Coupled high wall heat flux and supercritical methane heating with low density near the forward outlet | Reduce hot-wall temperature through increased coolant flow and wetted area; lower local metal temperature at the forward channel end; confirm coking margin with the revised channel and manifold design |
| P3-04 | Phase 3 1D CHT | Total channel plus manifold pressure drop 17.14 bar RANS and 22.44 bar Bartz vs 5 bar target and 10 bar hard limit, both fail; smooth-wall lower bound 8.96 bar RANS and 10.85 bar Bartz | Accelerating supercritical methane density drop (4.6 to 5.7 bar), high rough-wall friction (9.7 to 13.4 bar at ks = 60 um), and outlet manifold loss (2.7 to 3.2 bar) | Enlarge channel flow area and hydraulic diameter in the barrel and bell, reduce channel count or increase parallel flow area while respecting the 1.5 mm minimum rib, lower internal roughness by process control or abrasive flow finishing, and redesign the forward outlet manifold to reduce exit loss |
| P3-05 | Phase 3 1D transfer-line check | 18 mm ID transfer line: 209 to 255 m/s, Mach 0.347 to 0.402, total dP 7.39 to 9.02 bar vs 5 bar line target; 24 mm ID fallback gives 118 to 144 m/s and dP 2.46 to 3.00 bar | Small 18 mm bore with low-density supercritical outlet state and five bellows plus three R35 bends | Upsize the transfer line to 24 mm ID / 28 mm OD; upsize the forward outlet port bore from 18 mm to 24 mm so the manifold port does not remain the bottleneck; recheck bellows, bends and support bracket envelope |
| P3-06 | Phase 3 rough-wall sensitivity | Norris rough-wall sensitivity lowers 1D peak T_wg to 996 K RANS and 1,034 K Bartz and the 3D RANS throat-region peak to 842 K, but channel-region and head-end peaks remain above 900 K and dP rises to 19.25 bar RANS and 25.93 bar Bartz; LPBF Ra = 15 um assumed | As-built LPBF internal roughness enhances heat transfer but also raises friction sharply | Specify and verify an internal channel surface finish target for Rev A.2, require flow-test measurement of as-built channel pressure drop, and combine roughness control with the channel area and head-end cooling changes from P3-01, P3-03 and P3-04 |

Analysis corrections completed in this patch and not hardware defects: signed meridian curvature now forces F_curv = 1.0 on the convex R12 corner at s = 313 to 320 mm, removing the artificial 513 K wall-temperature plunge; the 3D liner-to-jacket interface uses shared nodes with 99.7 percent interface node parity on the fine mesh, with the residual 0.3 percent limited to thin locked-STEP boundary-curve segmentation. Phase 2B plume status remains a modeling caveat, not a hardware finding.

## Phase 4 findings (reserved, not started)

| ID | Phase | Metric vs limit | Root cause | Proposed Rev A.2 design fix |
|---|---|---|---|---|
| P4-STR-01 | Phase 4 thermo-structural | Reserved for throat hoop and axial stress vs closed-form channel-wall check | Pending Phase 4 analysis | Pending |
| P4-STR-02 | Phase 4 low-cycle fatigue | Reserved for GRCop-42 plastic strain range and Coffin-Manson life vs 100-cycle target | Pending Phase 4 analysis | Pending |
| P4-PRF-01 | Phase 4 cold proof hydrotest | Reserved for 45 bar chamber / 120 bar coolant and 0 / 120 bar coolant yield margins | Pending Phase 4 analysis | Pending |
| P4-JNT-01 | Phase 4 bolted joint | Reserved for NASA-STD-5020B separation, bolt stress, slip and CTE thermal preload margins | Pending Phase 4 analysis | Pending |
| P4-LUG-01 | Phase 4 TVC lug and ring | Reserved for lug, gusset and ring stress under 6 deg TVC side load and overturning moment | Pending Phase 4 analysis | Pending |
| P4-MOD-01 | Phase 4 modal | Reserved for first six modes, first global bending above 200 Hz and bell ovalization below 200 Hz | Pending Phase 4 analysis | Pending |
