import unittest
from v2_comparison import baseline, metrics
from benchmark.calendar_study import load


class BaselineTest(unittest.TestCase):
    def test_cash_and_full_entry_match_independent_fee_formula(self):
        for window in load().values():
            cash = baseline(window)
            self.assertEqual(cash['net_return'],0)
            self.assertEqual(cash['max_drawdown'],0)
            self.assertEqual(metrics([cash])['sol_exposure'],0)
            hold = baseline(window,True)
            quantity = 10000/(window[7][1]*1.001*1.0025)
            self.assertAlmostEqual(hold['ledger'][0]['fill_result']['sol'],quantity)
            self.assertAlmostEqual(hold['net_return'],quantity*window[-1][4]/10000-1)
            self.assertEqual(len(hold['ledger']),21)
            self.assertEqual(sum(e['decision']['action']=='buy' for e in hold['ledger']),1)
            self.assertAlmostEqual(metrics([hold])['sol_exposure'],1)
            self.assertEqual(metrics([hold])['blocked'],0)
            self.assertEqual(sum(e['fill_result']['qty']!=0 for e in hold['ledger']),1)

    def test_initial_equity_counts_in_drawdown(self):
        window=[[i*86400,100,100,100,100] for i in range(28)]
        hold=baseline(window,True)
        expected=1-1/(1.001*1.0025)
        self.assertAlmostEqual(hold['max_drawdown'],expected)
        self.assertAlmostEqual(hold['net_return'],-expected)
