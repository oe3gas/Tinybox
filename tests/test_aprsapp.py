"""CR152: the APRS program (tbclient/aprsapp.py) - stations, bulletins, groups, queries,
own position / status / objects, services, persistence."""

from __future__ import annotations

import unittest

from prcore import aprs
from prcore import aprsmsg as am
from tbclient.aprsapp import BLN_STEPS, QUERY_SEC, SERVICES, AprsApp

ME = "OE3GAS-10"
HOME = (48.5641, 16.0789)


class Clock:
    def __init__(self) -> None:
        self.t = 1_800_000_000.0

    def __call__(self) -> float:
        return self.t


class AppTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.sent: list[bytes] = []
        self.m = am.Messenger(ME, lambda i: self.sent.append(i), now=self.clock)
        self.app = AprsApp(self.m, lambda i: self.sent.append(i), lambda: HOME, "/-", now=self.clock)

    def frame(self, src, path, info, rep=None, dest="APDR16"):
        rep = rep if rep is not None else [True] * len(path)
        a = aprs.decode(dest, src, path, rep, info, now=self.clock.t)
        self.app.heard(src, [p + ("*" if r else "") for p, r in zip(path, rep)], info, a, HOME)
        return a

    def test_stations(self):
        self.frame("OE3ABC-9", ["OE3XWJ-10", "WIDE2"], b"=4807.19N/01656.63E-QRV")
        self.frame("OE3DEF", [], b"!4833.85N/01604.73E-", rep=[])
        self.frame("OE3DEF", [], b">QRV 145.500", rep=[])
        st = self.app.stations
        self.assertEqual((st["OE3ABC-9"]["msg"], st["OE3ABC-9"]["via"]), (True, "OE3XWJ-10"))
        self.assertGreater(st["OE3ABC-9"]["km"], 50)
        self.assertEqual((st["OE3DEF"]["msg"], st["OE3DEF"]["via"], st["OE3DEF"]["status"]),
                         (False, "direct", "QRV 145.500"))
        self.frame("OE3XWJ-10", [], b"}OK2MIT-7>APDR16,TCPIP,OE3XWJ-10*:=5000.00N/01430.00E-", rep=[])
        self.assertEqual(st["OK2MIT-7"]["via"], "internet")
        self.assertNotIn(ME, st)

    def test_bulletins(self):
        for src, info in (("OE3ABC", b":BLN1     :Treffen Freitag 19h"), ("OE3XWJ-10", b":BLNA     :Digi down Sunday"),
                          ("DL1ABC", b":BLN4WX   :Storm warning"), ("OE3ABC", b":BLN1     :Treffen Freitag 19h")):
            self.app.message_seen(am.parse(src, info))
        b = {k: (v["kind"], v["group"], v["n"]) for k, v in self.app.bulletins.items()}
        self.assertEqual(b, {"OE3ABC>BLN1": ("general", "", 2), "OE3XWJ-10>BLNA": ("announcement", "", 1),
                             "DL1ABC>BLN4WX": ("group", "WX", 1)})

    def test_own_bulletin_decays_and_ends(self):
        self.assertIsNone(self.app.command("bln", "1", "Fieldday Samstag", {"hours": 1}))
        self.assertEqual(self.sent[-1], b":BLN1     :Fieldday Samstag")
        at = []
        start = self.clock.t
        while self.clock.t < start + 3700:
            self.clock.t += 10
            n = len(self.sent)
            self.app.tick()
            if len(self.sent) > n:
                at.append(round(self.clock.t - start))
        self.assertEqual([round(x, -1) for x in at[:5]], [60, 180, 420, 900, 1800])
        self.assertTrue(self.app.own_bln[0]["stopped"])          # ended after 1 h
        self.assertLessEqual(len(at), len(BLN_STEPS) + 2)
        self.assertIn("line 0-9", self.app.command("bln", "X", "text", {}))

    def test_bulletin_stop(self):
        self.app.command("bln", "0", "Test", {"hours": 2})
        self.app.command("bln_stop", self.app.own_bln[0]["id"], "", {})
        self.clock.t += 100
        n = len(self.sent)
        self.app.tick()
        self.assertEqual(len(self.sent), n)

    def test_groups(self):
        self.assertIsNone(self.app.command("join", "aprsats", "", {}))
        self.assertTrue(self.sent[-1].startswith(b":ANSRVR   :J APRSATS{"))
        msg = self.m.heard("OE3XWJ-10", b"}DL1ABC-7>APDR16,TCPIP,OE3XWJ-10*::OE3GAS-10:CQ APRSATS ISS pass 20:15{3")
        self.app.message_to_us(msg)
        g = self.app.snapshot()["groups"][0]
        self.assertEqual((g["name"], g["msgs"][0]["call"], g["msgs"][0]["text"]), ("APRSATS", "DL1ABC-7", "ISS pass 20:15"))
        self.app.command("cq", "APRSATS", "QRV", {})
        self.assertTrue(self.sent[-1].startswith(b":ANSRVR   :CQ APRSATS QRV{"))
        self.app.command("members", "APRSATS", "", {})
        self.assertTrue(self.sent[-1].startswith(b":ANSRVR   :? APRSATS{"))
        self.app.command("describe", "", "", {})
        self.assertTrue(self.sent[-1].startswith(b":ANSRVR   :D{"))
        self.app.command("join", "HOTG", "", {})
        self.clock.t += 3600
        self.assertIsNone(self.app.command("keep", "", "", {}))
        self.assertTrue(self.sent[-1].startswith(b":ANSRVR   :K APRSATS HOTG{"))
        self.assertEqual(self.app.groups["HOTG"]["joined_at"], self.clock.t)
        self.app.command("keep", "HOTG", "", {})
        self.assertTrue(self.sent[-1].startswith(b":ANSRVR   :K HOTG{"))
        self.app.command("leave", "HOTG", "", {})
        self.app.command("leave", "APRSATS", "", {})
        self.assertEqual(self.app.groups, {})
        self.assertIn("group name", self.app.command("join", "a b!", "", {}))
        self.assertIn("no group", self.app.command("keep", "", "", {}))

    def ans(self, text):
        self.n = getattr(self, "n", 0) + 1
        self.app.message_to_us(self.m.heard("OE3XLR", b"}ANSRVR>APRS,TCPIP,OE3XLR*::OE3GAS-10:" + text.encode()
                                            + b"{" + str(self.n).encode()))

    def test_ansrvr_answers_go_to_groups(self):
        """CR156: ANSRVR's answers are sorted into the Groups tab."""
        self.ans("NETTEL(1) EmComm Group by W4MSI & KO4YES Own:W4MSI-14")
        self.ans("LOUNGE(1) <Description> Own:EA7LQE-7")
        self.ans("BIGGRP(2) a very long description that ANSRVR splits")
        self.ans("Own:K7XYG-7")
        self.ans("14 Members In APRSATS")
        snap = self.app.snapshot()
        d = {e["name"]: e for e in snap["directory"]}
        self.assertEqual((d["NETTEL"]["members"], d["NETTEL"]["owner"], d["NETTEL"]["desc"]),
                         (1, "W4MSI-14", "EmComm Group by W4MSI & KO4YES"))
        self.assertNotIn("desc", d["LOUNGE"])
        self.assertEqual(d["BIGGRP"]["owner"], "K7XYG-7")
        self.assertEqual(d["APRSATS"]["members"], 14)
        self.ans("No Memberships")
        self.assertEqual(self.app.snapshot()["ansrvr"]["mine"], [])
        self.ans("Member Of APRSIS32(15) ISS(9)")
        snap = self.app.snapshot()
        self.assertEqual(snap["ansrvr"]["mine"], ["APRSIS32", "ISS"])
        self.assertEqual({e["name"]: e["members"] for e in snap["directory"]}["ISS"], 9)
        self.ans("Now Monitoring HOTG")
        self.assertIsNotNone(self.app.snapshot()["groups"][0]["confirmed"])
        self.assertEqual(len(self.app.snapshot()["ansrvr"]["log"]), 8)
        app2 = AprsApp(self.m, lambda i: None, lambda: HOME, "/-", now=self.clock)
        app2.load(self.app.dump())
        self.assertIn("NETTEL", app2.directory)
        self.assertEqual(app2.ansrvr["mine"], ["APRSIS32", "ISS"])

    def test_query_and_answer(self):
        self.assertIsNone(self.app.command("query", "OE3XWJ-10", "?APRSP", {}))
        self.assertEqual(self.sent[-1], b":OE3XWJ-10:?APRSP")              # no number for a query
        self.clock.t += 20
        self.frame("OE3XWJ-10", [], b"!4807.19N/01656.63E#Digi", rep=[])
        ans = self.app.queries["OE3XWJ-10"]["answer"]
        self.assertTrue(ans["text"].startswith("position 48.1198, 16.9438"))
        self.app.command("query", "OE3ABC", "?APRSD", {})
        self.clock.t += QUERY_SEC + 1
        self.frame("OE3ABC", [], b">late", rep=[])
        self.assertIsNone(self.app.queries["OE3ABC"]["answer"])            # too late
        self.assertEqual(self.app.command("query", "OE3ABC", "?RM -RF", {}), "unknown query")

    def test_position_status_object(self):
        self.assertIsNone(self.app.command("position", "", "Gerhard", {"freq": "145.5"}))
        self.assertEqual(self.sent[-1], b"=4833.85N/01604.73E-145.500MHz Gerhard")
        self.assertIn("frequency", self.app.command("position", "", "", {"freq": "abc"}))
        self.assertIsNone(self.app.command("status", "", "QRV für dich", {}))
        self.assertEqual(self.sent[-1], b">QRV fuer dich")
        self.assertIsNone(self.app.command("object", "Fieldday", "OE3 FD", {"sym": "/;", "lat": "48.6", "lon": "16.1"}))
        self.assertRegex(self.sent[-1].decode(), r"^;Fieldday \*\d{6}z4836\.00N/01606\.00E;OE3 FD$")
        self.assertIsNone(self.app.command("kill", "Fieldday", "", {}))
        self.assertRegex(self.sent[-1].decode(), r"^;Fieldday _\d{6}z")
        self.assertIn("object name", self.app.command("object", "Feld!day", "", {}))
        self.assertEqual(self.app.command("object", "A", "", {"sym": "XX"}), "unknown symbol")

    def test_conversations_unread(self):
        self.m.heard("OE3ABC", b":OE3GAS-10:hallo{1")
        self.m.send("OE3ABC", "servus")
        conv = self.app.conversations()
        self.assertEqual((conv[0]["call"], conv[0]["unread"]), ("OE3ABC", 1))
        self.clock.t += 1
        self.app.command("read", "OE3ABC", "", {})
        self.assertEqual(self.app.snapshot()["unread"], 0)

    def test_persist_stops_bulletins(self):
        self.app.command("bln", "1", "x", {})
        self.app.command("join", "APRSATS", "", {})
        data = self.app.dump()
        app2 = AprsApp(self.m, lambda i: self.sent.append(i), lambda: HOME, now=self.clock)
        app2.load(data)
        self.assertTrue(app2.own_bln[0]["stopped"])          # nothing goes on by itself after a restart
        self.assertIn("APRSATS", app2.groups)
        app2.load({"v": 1, "stations": {"bad call!": {}}, "groups": {"a b": {}}})
        self.assertEqual((app2.stations, app2.groups), ({}, {}))

    def test_services_listed(self):
        calls = [s["call"] for s in SERVICES]
        self.assertEqual(calls, ["MPAD", "EMAIL-2", "WHO-IS", "SMSGTE", "WXBOT", "WLNK-1"])
        for s in SERVICES:
            for _, t in s["templates"]:
                am.check_text(am.to_ascii(t))
        self.assertIsNone(self.app.command("msg", "MPAD", "wx jn88", {}))
        self.assertTrue(self.sent[-1].startswith(b":MPAD     :wx jn88{"))


if __name__ == "__main__":
    unittest.main()
