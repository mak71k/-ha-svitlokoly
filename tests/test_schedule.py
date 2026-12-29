from datetime import datetime, timedelta
import unittest
from custom_components.svitlokoly.schedule import KYIV, evaluate, parse


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 25, 23, 10, tzinfo=KYIV)
        self.day = self.now.date()

    def test_cross_midnight(self):
        days = {self.day: "+"*47+"-", self.day+timedelta(days=1): "--"+"+"*46}
        result = evaluate(days, self.now)
        self.assertEqual(result["minutes"], 20)
        self.assertEqual(result["restore"].astimezone(KYIV).hour, 1)

    def test_missing_tomorrow(self):
        self.assertIsNone(evaluate({self.day: "-"*48}, self.now)["restore"])

    def test_missing(self):
        self.assertEqual(evaluate({}, self.now)["status"], "unknown")

    def test_possible(self):
        self.assertEqual(evaluate({self.day:"?"*48}, self.now)["status"], "possible")

    def test_codes(self):
        key = str(int(self.now.replace(hour=0,minute=0).timestamp()))
        payload = {"fact":{"data":{key:{"GPV1.1":{"1":"first","2":"second","3":"msecond","4":"mfirst"}}}}}
        self.assertEqual(parse(payload, self.now)["1.1"][self.day][:8], "-++-+??+")
        self.assertFalse(parse(payload, self.now+timedelta(days=1)))
        payload["lastUpdateStatus"] = {"ok":False}
        self.assertFalse(parse(payload, self.now))

    def test_tomorrow_only(self):
        days = {self.day+timedelta(days=1): "++--"+"+"*44}
        result = evaluate(days, self.now)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["minutes"], 110)

    def test_final_second(self):
        now = self.now.replace(minute=29, second=59, microsecond=500000)
        self.assertEqual(evaluate({self.day: "+"*47+"-"}, now)["minutes"], 1)
