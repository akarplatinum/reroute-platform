import unittest
from PIL import ImageChops
import workflow_revision as w
class WorkflowTest(unittest.TestCase):
 def test_connected_money(self):
  self.assertEqual(w.money(1),{'price':35,'wholesale':20,'channel_costs':10,'seller_payout':25,'reseller_margin':5})
  self.assertEqual(w.money(10)['seller_payout'],20);self.assertEqual(w.money(10)['wholesale'],20)
 def test_visible_execution(self):
  self.assertEqual(w.desktop_state(3)['tab'],'Notes')
  self.assertEqual(w.desktop_state(12)['document'],'Prepared')
  self.assertEqual(w.desktop_state(15)['document'],'Sent (demo)')
  self.assertEqual(w.desktop_state(19)['record'],'Updated (demo)')
  self.assertEqual(w.desktop_state(19)['planned_units'],180)
 def test_typing_is_visible(self):
  self.assertLess(len(w.typed('Prepare the plan',.2,0,1)),len(w.typed('Prepare the plan',.9,0,1)))
if __name__=='__main__':unittest.main()
