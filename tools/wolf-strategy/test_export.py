import unittest
import tempfile
import json
from pathlib import Path
from export import export

class ExportTest(unittest.TestCase):
    def test_allowlist_and_historical_result(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def put(p,x):
                path=root/p
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(json.dumps(x),encoding="utf-8")
            checkpoint="2026-12-11-US-2330"
            rules=[dict(wolf=f"W{i:02}",name=f"Wolf {i}",strategy_version="TEST",entry_rule="Test",exit_rule="Test",position_cap=.1,cash_reserve=.2,drawdown_freeze=.1,private="discard") for i in range(1,14)]
            put("suite/config/rules-gen0.json",rules)
            put(f"checkpoints/{checkpoint}/checkpoint.json",dict(evaluated_at="2026-12-11T15:23:39Z",market="US",reconciliation=dict(transactions=0,decisions=13),result="13 HOLD_CASH",w13=dict(stale=True,host="sensitive")))
            put(f"checkpoints/{checkpoint}/outcomes.json",[dict(wolf=f"W{i:02}",strategy_version="TEST",qualifying_candidates=[],outcomes=[dict(instrument="NYSE:TEST",passed=False)]) for i in range(1,13)])
            result=export(root,checkpoint)
            self.assertEqual(len(result["wolves"]),13)
            self.assertIsNone(result["wolves"][-1]["screened"])
            self.assertNotIn("private",result["wolves"][0])
            self.assertNotIn("sensitive",json.dumps(result))
            with self.assertRaises(ValueError):
                export(root,"../bad")
if __name__=="__main__":
    unittest.main()
