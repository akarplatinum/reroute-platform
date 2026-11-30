import unittest,json
from pathlib import Path
class SoundPlanTest(unittest.TestCase):
 def test_plan_covers_story_and_has_no_voice(self):
  import build
  events=build.plan()
  self.assertGreater(len(events),60)
  for moment,kind in [(90,'portal'),(93,'portal'),(96,'portal'),(102,'standoff'),(142.6,'typing'),(154,'send'),(157.5,'confirm')]:
   self.assertTrue(any(abs(e['at']-moment)<.01 and e['kind']==kind for e in events),(moment,kind))
  self.assertTrue(all(0<=e['at']<180 for e in events));self.assertTrue(all(e['kind'] not in ['voice','narration','music'] for e in events))
if __name__=='__main__':unittest.main()
