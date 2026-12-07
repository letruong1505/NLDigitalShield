import os
import tempfile
import unittest

from shield import config as C
from shield import remote as R
from shield import service as SV

POLICY = {
    "daily_limit_minutes": 90, "start": "08:00", "end": "20:30", "game_quota_minutes": 30,
    "blocked_apps": ["Minecraft.exe"], "block_youtube": False, "block_shorts": True,
    "block_gambling": True, "track_apps": True,
}


class PolicyToConfigTest(unittest.TestCase):
    def test_maps_fields_and_applies_one_schedule_to_all_days(self):
        cfg = C.validate(dict(C.DEFAULT))
        new = R.policy_to_config(cfg, POLICY)
        self.assertEqual(new["daily_limit_minutes"], 90)
        self.assertEqual(new["blocked_games"], ["Minecraft.exe"])
        self.assertFalse(new["block_youtube"])
        for day in range(7):
            self.assertEqual(new["schedule"][str(day)], {"start": "08:00", "end": "20:30"})


class ApplyRemotePolicyTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.cfg_path = os.path.join(self.dir, "config.json")
        C.save(self.cfg_path, C.validate(dict(C.DEFAULT)))

    def test_applies_new_version_once(self):
        state = {}
        SV._apply_remote_policy(self.dir, {"policy": POLICY, "policy_version": 5}, state)
        self.assertEqual(state["policy_version"], 5)
        self.assertEqual(C.load(self.cfg_path)["daily_limit_minutes"], 90)
        # Phien ban cu hoac bang nhau khong ghi de
        state_before = dict(state)
        SV._apply_remote_policy(self.dir, {"policy": dict(POLICY, daily_limit_minutes=10), "policy_version": 5}, state)
        self.assertEqual(state, state_before)
        self.assertEqual(C.load(self.cfg_path)["daily_limit_minutes"], 90)

    def test_no_policy_does_nothing(self):
        state = {}
        SV._apply_remote_policy(self.dir, {}, state)
        self.assertEqual(state, {})


if __name__ == "__main__":
    unittest.main()
