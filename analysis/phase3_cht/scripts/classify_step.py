#!/usr/bin/env python3
"""Classify all surfaces of the locked 30 deg STEP and mark paired interfaces."""
from __future__ import annotations
import csv, json, math, sys
from collections import Counter
from pathlib import Path
import gmsh, numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"src")); from tca import design as D
GEOM=D.build_geometry(D.solve_sea_level_expansion()["epsilon"]); X0=GEOM.x_start
rows=list(csv.DictReader((ROOT/"analysis"/"results"/"phase3_channel_geometry.csv").open()))
S_G=np.array([float(r["s_mm"]) for r in rows]); RF_G=np.array([float(r["r_floor_mm"]) for r in rows]); RA_G=np.array([float(r["r_apex_mm"]) for r in rows])
def r_inner_mm(s):
    x=X0+s/1000.0
    if x<GEOM.x_start-1e-9 or x>GEOM.l_div+1e-9: return float("nan")
    return GEOM.r_inner(x)*1000.0
def rf(s): return float(np.interp(s,S_G,RF_G))
def ra(s): return float(np.interp(s,S_G,RA_G))
def main():
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); gmsh.model.add("s")
    gmsh.model.occ.importShapes(str(ROOT/"exports"/"revA1"/"tca_sector_30deg.step")); gmsh.model.occ.synchronize()
    vols=[]
    for d,v in gmsh.model.getEntities(3):
        surfs=[t for dd,t in gmsh.model.getBoundary([(d,v)],oriented=False) if dd==2]
        info={}
        for t in surfs:
            bb=np.array(gmsh.model.getBoundingBox(2,t)); a=float(gmsh.model.occ.getMass(2,t)); c=np.array(gmsh.model.occ.getCenterOfMass(2,t))
            info[t]=(a,bb,c)
        vols.append((v,surfs,info))
    def maxx(x): return max(x[2][t][1][3] for t in x[1])
    vols.sort(key=maxx)
    liner,jacket=vols[0],vols[1]
    pairL=set(); pairJ=set(); pairs=[]
    for tj in jacket[1]:
        aj,bbj,cj=jacket[2][tj]; best=None; bd=1e18
        for tl in liner[1]:
            al,bbl,cl=liner[2][tl]
            if abs(al-aj)/max(aj,1e-9)<2e-3:
                d=float(np.max(np.abs(bbl-bbj)))
                if d<0.02 and d<bd: bd=d; best=tl
        if best is not None:
            pairJ.add(tj); pairL.add(best); pairs.append((best,tj))
    def classify(t, is_iface, vol):
        bnd=gmsh.model.getBoundary([(2,t)],recursive=True,oriented=False)
        pts=[gmsh.model.getValue(0,tt,[]) for dd,tt in bnd if dd==0]
        arr=np.array(pts,float); x,y,z=arr[:,0],arr[:,1],arr[:,2]; r=np.hypot(x,y); s=-z; th=np.degrees(np.arctan2(y,x))
        is_sym=bool(np.all(np.abs(th-0.0)<0.08) or np.all(np.abs(th-30.0)<0.08))
        gas_ok=True
        for si,ri in zip(s,r):
            if si<-0.25 or si>488.25: gas_ok=False; break
            rr=r_inner_mm(max(0.0,min(488.11,si)))
            if not math.isfinite(rr) or abs(ri-rr)>0.25: gas_ok=False; break
        is_gas=bool(gas_ok and not is_iface and not is_sym)
        is_chan=True
        for si,ri in zip(s,r):
            if not(9.8<=si<=470.2) or not(rf(si)-0.35<=ri<=ra(si)+0.35): is_chan=False; break
        is_fwd=True
        for si,ri in zip(s,r):
            if not(9.8<=si<=49.4) or not(ra(si)-0.7<=ri<=67.3): is_fwd=False; break
        is_aft=True
        for si,ri in zip(s,r):
            if not(433.9<=si<=478.3) or not(ra(si)-0.7<=ri<=ra(si)+8.8): is_aft=False; break
        is_cool=bool((is_chan or is_fwd or is_aft) and not is_iface and not is_sym and not is_gas)
        if is_iface: return "interface"
        if is_sym: return "symmetry"
        if is_gas: return "gas_hot_wall"
        if is_cool: return "coolant_wall"
        return "outer_ambient"
    out=[]; counts=Counter()
    for vol_name,vol,pairset in (("liner",liner,pairL),("jacket",jacket,pairJ)):
        for t in vol[1]:
            a,bb,c=vol[2][t]; cat=classify(t,t in pairset,vol_name); counts[cat]+=1
            out.append({"tag":t,"volume":vol_name,"category":cat,"area_mm2":a,
                        "bbox":[float(v) for v in bb],"centroid_mm":[float(v) for v in c],
                        "interface_pair": (next((b for a2,b in pairs if a2==t),None) if vol_name=="liner" else next((a2 for a2,b in pairs if b==t),None))})
    gmsh.finalize()
    res={"source_step":"exports/revA1/tca_sector_30deg.step","liner_tag":liner[0],"jacket_tag":jacket[0],
         "paired_interface_faces":len(pairs),"paired_interface_area_mm2":float(sum(liner[2][a][0] for a,b in pairs)),
         "surface_counts":dict(counts),"surfaces":out}
    outpath=ROOT/"analysis"/"results"/"phase3_surface_classification.json"
    outpath.write_text(json.dumps(res,indent=2)+"\n")
    print(json.dumps({k:res[k] for k in ("liner_tag","jacket_tag","paired_interface_faces","paired_interface_area_mm2","surface_counts")},indent=2))
if __name__=="__main__": main()
