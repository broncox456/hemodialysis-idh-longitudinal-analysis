"""Create an entirely synthetic workbook for reproducibility demonstrations.
No real patient data, no local cohort fitting, no names, no clinical claims.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError("Choose a new synthetic output")
    a.output.parent.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(405)
    records=[]
    for j in range(60):
        pid=f"SYN{j+1:03}"
        age=int(rng.integers(35,83));male=rng.integers(0,2)
        access=rng.choice(["FAV","Catéter permanente","Catéter transitorio"],p=[.5,.3,.2])
        hb=float(np.clip(rng.normal(10.5,1.2),7,14));fevi=int(rng.random()<.25);inf=int(rng.random()<.2)
        dry=float(rng.uniform(50,100));tendency=rng.normal(0,8)
        for s in range(8):
            pre=float(np.clip(rng.normal(142,17),100,195))
            prescribed=float(rng.uniform(1000,4000));duration=float(rng.integers(200,250))
            # Independent synthetic design; not calibrated to any observed cohort.
            drop=float(14+0.09*(prescribed/dry)+0.15*(age-55)+tendency+rng.normal(0,13))
            values=np.clip(pre-np.array([.3,.7,1,.9,.6])*drop+rng.normal(0,8,5),60,230)
            nadir=float(values.min())
            y=int((nadir<93) or (rng.random()<.20))
            if y and rng.random()<.3:duration-=30
            d={"id_paciente":pid,"fecha":pd.Timestamp("2000-01-01")+pd.Timedelta(days=2*s),
               "sexo":"M" if male else "F","edad":age,"acceso_vascular":access,
               "peso_seco_kg":dry,"hb_gdl":hb,"fevi_reducida":fevi,"infeccion_3m":inf,
               "idwg_kg":np.nan if j<3 else float(rng.uniform(.5,4)),
               "uf_programada_ml":prescribed,"duracion_sesion_min":duration,
               "ufr_ml_kg_h":prescribed/(dry*duration/60),"ta_sistolica_pre":pre,
               "ta_diastolica_pre":float(rng.uniform(60,90)),"ta_diastolica_90min":float(rng.uniform(55,80)),
               "probable_idh":y,"min_sys":nadir,"drop_sys_max":pre-nadir,
               "bolo_salino":int(y and rng.random()<.6)}
            for c,val in zip(["ta_sistolica_30min","ta_sistolica_60min","ta_sistolica_90min","ta_sistolica_120min","ta_sistolica_final"],values):
                d[c]=val
            records.append(d)
    pd.DataFrame(records).to_excel(a.output,index=False)
    print("SYNTHETIC DEMONSTRATION WORKBOOK:",len(records),"fictional sessions")
if __name__=="__main__": main()
