import sys,unittest
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from analyze_hemobp import model,model_spec
from validate_external_cohort import predict_from_spec

class TestFrozenModel(unittest.TestCase):
    def test_reconstruct_frozen_probabilities(self):
        rng=np.random.default_rng(41)
        d=pd.DataFrame({"baseline_sbp":rng.normal(135,20,250),"baseline_dbp":rng.normal(75,10,250)})
        y=(d.baseline_sbp+rng.normal(0,20,250)<135).astype(int)
        d.loc[d.index[::7],"baseline_dbp"]=np.nan
        m=model().fit(d,y)
        spec=model_spec(m,list(d.columns))
        held=d.iloc[:40].copy()
        held.loc[held.index[::3],"baseline_dbp"]=np.nan
        np.testing.assert_allclose(m.predict_proba(held)[:,1],predict_from_spec(held,spec),rtol=0,atol=1e-12)
    def test_no_indicator_for_unseen_missing_column(self):
        rng=np.random.default_rng(12)
        d=pd.DataFrame({"baseline_sbp":rng.normal(130,15,100)})
        y=(d.baseline_sbp<130).astype(int)
        m=model().fit(d,y);spec=model_spec(m,list(d.columns))
        held=pd.DataFrame({"baseline_sbp":[100.,120.,150.]})
        np.testing.assert_allclose(m.predict_proba(held)[:,1],predict_from_spec(held,spec),atol=1e-12)
if __name__=="__main__":unittest.main()
