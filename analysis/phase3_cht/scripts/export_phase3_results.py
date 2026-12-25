#!/usr/bin/env python3
"""Export converged 3D nodal temperature fields for Phase 4."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import meshio
ROOT=Path(__file__).resolve().parents[3]
RES=ROOT/"analysis"/"results"
RD=ROOT/"analysis"/"phase3_cht"/"runs"
def main():
    for case in ("rans","bartz","rans_norris"):
        d=np.load(RD/f"iter_results_{case}_fine"/"iter3.npz")
        T=d["T"]; coords=d["node_coords"]; conn=d["tet10_conn"]; zid=d["tet_zone_id"]
        conn_vtk=conn[:,[0,1,2,3,4,5,6,7,9,8]]
        m=meshio.Mesh(points=coords, cells=[("tetra10",conn_vtk)], point_data={"temperature_K":T},
                      cell_data={"zone_id":[zid]})
        meshio.write(RES/f"phase3_3d_temp_{case}.vtu", m)
        np.savez_compressed(RES/f"phase3_3d_temp_{case}.npz", node_coords=coords, temperature_K=T,
                            tet10_conn=conn, tet10_conn_vtk=conn_vtk, tet_zone_id=zid,
                            node_tags=np.arange(1,len(T)+1))
        imax=int(np.argmax(T)); imin=int(np.argmin(T))
        meta={"case":case,"source_run":f"phase3_cht_{case}_fine_3","n_nodes":int(len(T)),
              "n_tet10":int(len(conn)),"min_temperature_K":float(T[imin]),"max_temperature_K":float(T[imax]),
              "max_location_m":coords[imax].tolist(),"min_location_m":coords[imin].tolist(),
              "vtu":f"analysis/results/phase3_3d_temp_{case}.vtu",
              "mesh_mapping":"node_coords and temperature_K arrays are 1:1 in the exported VTU; tet10_conn is straight-sided Gmsh ordering"}
        (RES/f"phase3_3d_temp_{case}.json").write_text(json.dumps(meta,indent=2)+"\n")
        print(case, meta["n_nodes"], meta["n_tet10"], meta["min_temperature_K"], meta["max_temperature_K"])
if __name__=="__main__": main()
