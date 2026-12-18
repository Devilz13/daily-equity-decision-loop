import unittest
from runner import initial,check_state,features,predicate,fee,digest,append
from datetime import datetime,timezone
class RuntimeTest(unittest.TestCase):
    def test_generation_and_no_mutation(self):
        s=initial();check_state(s)
        self.assertEqual(sum(w["cash"] for w in s["wolves"]),26000)
        self.assertEqual(len(s["wolves"]),13)
        append(s,s["wolves"][0],"TEST",{"a":1},datetime.now(timezone.utc));check_state(s)
        s["events"][0]["details"]["a"]=2
        with self.assertRaises(ValueError):check_state(s)
    def test_fee_and_missing_evidence(self):
        self.assertGreater(fee(10,10,"SELL"),fee(10,10,"BUY"))
        ok,gaps=predicate({"all":[["a",">=",2],["b","=",True]]},{"a":3})
        self.assertFalse(ok);self.assertEqual(gaps,["b"])
    def test_features(self):
        x=[{"close":100+i,"high":101+i,"low":99+i,"volume":1000,"date":str(i)} for i in range(220)]
        out=features(x,x)
        self.assertTrue(out["close_above_sma50_above_sma200"])
        self.assertEqual(out["sector_excess_return_20d_pp"],0)
if __name__=="__main__":unittest.main()
