import unittest,sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from analyze_idh import access,binary,rates,cv_model

class TestClinicalPipeline(unittest.TestCase):
    def test_access(self):
        self.assertEqual(access("  CATÉTER permanente "),"permanent_catheter")
        self.assertEqual(access("cateter TRANSITORIO"),"temporary_catheter")
        self.assertEqual(access("FAV"),"fistula")
        self.assertEqual(access(None),"unknown")
        self.assertEqual(access("unrecognized"),"unknown")
    def test_invalid_label(self):
        with self.assertRaises(ValueError):binary(pd.Series([0,1,2]))
        self.assertTrue(np.isnan(binary(pd.Series([0,1,None])).iloc[-1]))
    def test_weighted_rates(self):
        ids=["A"]*3+["B","C","D","E"]
        df=pd.DataFrame({"id_paciente":ids,"event":[1,1,1,0,0,0,0]})
        a=rates(df,"event","synthetic")
        self.assertAlmostEqual(a["session_rate"],3/7)
        self.assertAlmostEqual(a["patient_mean_rate"],1/5)
        self.assertTrue(rates(df[df.id_paciente=="A"],"event","small")["suppressed"])
    def test_cv_no_patient_leakage(self):
        rng=np.random.default_rng(11)
        df=pd.DataFrame({"id_paciente":np.repeat(np.arange(30),6),"y":rng.binomial(1,.35,180),"x":rng.normal(size=180)})
        rows,folds=cv_model(df,"y",["x"])
        self.assertEqual(sum(r["test_sessions"] for r in folds),len(df))
        self.assertTrue(all(f["patient_overlap"]==0 for f in folds))
        self.assertTrue(0<=next(r["value"] for r in rows if r["metric"]=="AUROC")<=1)
if __name__=="__main__": unittest.main()
