#!/usr/bin/env python3
"""Mesh one clean volume (liner or jacket) of the locked 30 deg STEP as linear T4."""
from __future__ import annotations
import argparse, time
from pathlib import Path
import gmsh
ROOT=Path(__file__).resolve().parents[3]
STEP=ROOT/"exports"/"revA1"/"tca_sector_30deg.step"
OUT=ROOT/"analysis"/"phase3_cht"/"mesh"
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--volume",choices=["liner","jacket"],required=True)
    ap.add_argument("--tag",required=True)
    ap.add_argument("--throat-size",type=float,required=True)
    ap.add_argument("--global-size",type=float,required=True)
    args=ap.parse_args()
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0)
    gmsh.model.add("s"); gmsh.model.occ.importShapes(str(STEP)); gmsh.model.occ.synchronize()
    vols=gmsh.model.getEntities(3)
    def maxx(v): return max(gmsh.model.getBoundingBox(2,t)[3] for dd,t in gmsh.model.getBoundary([(3,v)],oriented=False) if dd==2)
    liner=min((v for d,v in vols),key=maxx); jacket=max((v for d,v in vols),key=maxx)
    keep,other=(liner,jacket) if args.volume=="liner" else (jacket,liner)
    gmsh.model.occ.remove([(3,other)],recursive=True); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.MshFileVersion",4.1); gmsh.option.setNumber("Mesh.Binary",0); gmsh.option.setNumber("Mesh.SaveAll",1)
    gmsh.option.setNumber("Mesh.ElementOrder",1); gmsh.option.setNumber("Mesh.Algorithm",1); gmsh.option.setNumber("Mesh.Algorithm3D",10)
    gmsh.option.setNumber("Mesh.MeshSizeMin",args.throat_size*0.8); gmsh.option.setNumber("Mesh.MeshSizeMax",args.global_size)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary",0); gmsh.option.setNumber("Mesh.MeshSizeFromPoints",0); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature",0)
    box=gmsh.model.mesh.field.add("Box")
    gmsh.model.mesh.field.setNumber(box,"VIn",args.throat_size); gmsh.model.mesh.field.setNumber(box,"VOut",args.global_size)
    gmsh.model.mesh.field.setNumber(box,"XMin",20.0); gmsh.model.mesh.field.setNumber(box,"XMax",55.0)
    gmsh.model.mesh.field.setNumber(box,"YMin",-2.0); gmsh.model.mesh.field.setNumber(box,"YMax",35.0)
    gmsh.model.mesh.field.setNumber(box,"ZMin",-380.0); gmsh.model.mesh.field.setNumber(box,"ZMax",-340.0)
    gmsh.model.mesh.field.setNumber(box,"Thickness",8.0); gmsh.model.mesh.field.setAsBackgroundMesh(box)
    t0=time.time(); gmsh.model.mesh.generate(3)
    path=OUT/f"{args.volume}_{args.tag}_t4.msh"; gmsh.write(str(path)); gmsh.finalize()
    print(f"wrote {path.name} in {time.time()-t0:.1f}s")
if __name__=="__main__": main()
