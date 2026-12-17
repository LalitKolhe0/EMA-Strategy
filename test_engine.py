import unittest
import pandas as pd
from engine import metrics,screen
class Test(unittest.TestCase):
 def test_flat(self):
  m=metrics(pd.Series([100.]*300)); self.assertAlmostEqual(m['spread'],0); self.assertAlmostEqual(m['distance'],0)
 def test_short(self): self.assertIsNone(metrics(pd.Series([100.]*199)))
 def test_screen(self):
  f=pd.DataFrame([['A','1H',.5,.5,False],['B','1H',1.5,1.5,True],['C','1H',1.5,3,True]],columns=['Stock','Timeframe','spread','distance','converging']); a,b=screen(f,1); self.assertEqual(a.Stock.tolist(),['B']); self.assertEqual(b.Stock.tolist(),['A'])
if __name__=='__main__': unittest.main()
