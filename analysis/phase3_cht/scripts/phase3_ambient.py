#!/usr/bin/env python3
"""Outer-jacket ambient convection sensitivity (h=10, T_inf=300 K)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"analysis"/"phase3_cht"/"scripts"))
import phase3_3d_cht as C
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--case",choices=["rans","bartz"],required=True); ap.add_argument("--tag",default="coarse"); args=ap.parse_args()
    meta=C.load_meta(args.tag); n_nodes=len(meta["node_coords"])
    it_dir=C.RUN_DIR/f"iter_results_{args.case}_{args.tag}"
    base=json.loads((it_dir/"iter3_analysis.json").read_text())
    zone_T=base["zone_mean_T_K"]; zone_k=C.zone_k_from_T(zone_T)
    gas_bundle=C.EX_DIR/f"gas_bundle_{args.case}"
    cool_bundle=C.EX_DIR/f"cool_bundle_{args.case}_3"
    job=C.make_job(args.case,args.tag,3,meta,gas_bundle,cool_bundle,zone_k,ambient=True,
                   run_name=f"phase3_cht_{args.case}_{args.tag}_ambient")
    job_path=C.JOB_DIR/f"phase3_cht_{args.case}_{args.tag}_ambient.json"
    job_path.write_text(json.dumps(job,indent=2)+"\n")
    out_dir=C.RUN_DIR/f"phase3_cht_{args.case}_{args.tag}_ambient"
    run=C.run_crucible(job_path,out_dir)
    T=C.extract_temperature(out_dir,n_nodes)
    d1d=C.load_1d(args.case)
    # Replace with final coupled coolant BC interpolated from iter3 march if present
    mp=it_dir/"march_iter3.csv"
    if mp.exists():
        import csv
        rows=list(csv.DictReader(mp.open()))
        d1d={k:np.array([float(r[k]) for r in rows]) for k in rows[0]}
    res=C.analyse_solution(meta,T,args.case,d1d,ambient=True)
    (it_dir/"ambient_analysis.json").write_text(json.dumps(res,indent=2)+"\n")
    np.savez_compressed(it_dir/"ambient_T.npz",T=T,node_coords=meta["node_coords"],tet10_conn=meta["tet10_conn"])
    print(json.dumps({k:res[k] for k in ["Q_gas_full360_kW","Q_coolant_full360_kW","Q_outer_sector_W","energy_imbalance_rel_gas_cool","T_wg_max_K","T_wg_throat_max_K","T_wg_head_end_max_K","T_wc_max_K"]},indent=2))
if __name__=="__main__": main()
