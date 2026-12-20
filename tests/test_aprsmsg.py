"""CR148: APRS messages (prcore/aprsmsg.py) and APRS On The Air (tbclient/ota.py)."""

from __future__ import annotations

import unittest

from prcore import aprsmsg as am
from tbclient.ota import ARM_SEC, OtaSession

ME = "OE3GAS-10"
OTA_IN = b"}OTA>APZ100,TCPIP,OE3XWJ-10*::OE3GAS-10:%s{%d"


class Clock:
    def __init__(self) -> None:
        self.t = 1_800_000_000.0

    def __call__(self) -> float:
        return self.t


def bot(text: str, n: int) -> bytes:
    return OTA_IN % (text.encode(), n)


class FormatTests(unittest.TestCase):
    def test_encode_and_parse(self):
        self.assertEqual(am.encode("OTA", "CHASE K7ABC-6", "26"), b":OTA      :CHASE K7ABC-6{26")
        m = am.parse("OE3XWJ-10", bot("PONG heard on RF", 901))
        self.assertEqual((m.src, m.to, m.text, m.num, m.via_is, m.gate),
                         ("OTA", ME, "PONG heard on RF", "901", True, "OE3XWJ-10"))
        a = am.parse("OTA", b":OE3GAS-10:ack26")
        self.assertEqual((a.kind, a.text), ("ack", "26"))
        r = am.parse("DL1ABC", b":OE3GAS-10:hello{AB}12")          # reply-ack
        self.assertEqual((r.num, r.replyack), ("AB", "12"))
        self.assertIsNone(am.parse("DL1ABC", b"!4807.19N/01656.63E-"))
        self.assertIsNone(am.parse("DL1ABC", b":not9:x"))

    def test_untrusted_text_is_cleaned(self):
        m = am.parse("DL1ABC", b":OE3GAS-10:hi\x1b[2J there" + b"x" * 100)
        self.assertNotIn("\x1b", m.text)
        self.assertLessEqual(len(m.text), am.TEXT_MAX)

    def test_check_text(self):
        for bad in ("", "a{b", "x" * 68, "pipe|", "tilde~", "umlaut ä"):
            with self.assertRaises(ValueError):
                am.check_text(bad)
        am.check_text("CHASE K7ABC-6 Hello from JN88")

    def test_to_ascii(self):
        """CR151: umlauts are written out, not refused."""
        self.assertEqual(am.to_ascii("Danke für die Punkte 73!"), "Danke fuer die Punkte 73!")
        self.assertEqual(am.to_ascii("Grüße, 7°C {x}|~ é\x07"), "Gruesse, 7 degC (x)/- e")
        sent = []
        m = am.Messenger(ME, sent.append, now=Clock())
        o = m.send("DL7PJ-15", "Danke für die Punkte 73!")
        self.assertEqual(o.text, "Danke fuer die Punkte 73!")
        self.assertEqual(sent[-1], b":DL7PJ-15 :Danke fuer die Punkte 73!{" + o.num.encode())

    def test_position(self):
        self.assertEqual(am.position(48.5641, 16.0789, "/-", "TinyBox Client"),
                         b"=4833.85N/01604.73E-TinyBox Client")
        self.assertEqual(am.position(-33.9, -70.65, "/-"), b"=3354.00S/07039.00W-")
        with self.assertRaises(ValueError):
            am.position(95, 0)


class MessengerTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.sent: list[bytes] = []
        self.m = am.Messenger(ME, lambda i: self.sent.append(i), now=self.clock)

    def test_retry_then_failed(self):
        o = self.m.send("OTA", "PING")
        self.assertEqual(len(self.sent), 1)
        for wait in am.RETRY_SEC:
            self.clock.t += wait
            self.assertTrue(self.m.tick())
        self.assertEqual((len(self.sent), o.state), (4, "sent"))
        self.clock.t += am.RETRY_SEC[-1]
        self.m.tick()
        self.assertEqual((len(self.sent), o.state), (4, "failed"))
        self.assertEqual(self.m.history[-1]["state"], "failed")

    def test_ack_stops_repeats(self):
        o = self.m.send("OTA", "PING")
        self.assertIsNotNone(self.m.heard("OE3XWJ-10", OTA_IN.replace(b"%s{%d", b"ack" + o.num.encode())))
        self.clock.t += 200
        self.m.tick()
        self.assertEqual((o.state, len(self.sent)), ("acked", 1))

    def test_incoming_acked_once_shown_once(self):
        first = self.m.heard("OE3XWJ-10", bot("PONG heard on RF", 7))
        self.assertIsNotNone(first)
        self.assertEqual(self.sent[-1], b":OTA      :ack7")
        self.clock.t += 2                                # the same frame over another digi
        self.assertIsNone(self.m.heard("OE3XBS-8", bot("PONG heard on RF", 7)))
        self.assertEqual(len(self.sent), 1)              # no second ack so soon
        self.clock.t += 60                               # the bot repeats: our ack was lost
        self.assertIsNone(self.m.heard("OE3XWJ-10", bot("PONG heard on RF", 7)))
        self.assertEqual(len(self.sent), 2)              # acked again, not shown again

    def test_not_for_us_ignored(self):
        self.assertIsNone(self.m.heard("OE3XWJ-10", b"}OTA>APZ100,TCPIP,OE3XWJ-10*::OK2MIT-7 :x{1"))
        self.assertEqual(self.sent, [])


class OtaTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.sent: list[bytes] = []
        self.beacons = 0
        self.m = am.Messenger(ME, lambda i: self.sent.append(i), now=self.clock)

        def beacon():
            self.beacons += 1
            return None
        self.ota = OtaSession(self.m, beacon, now=self.clock)

    def hear(self, text: str, n: int) -> None:
        msg = self.m.heard("OE3XWJ-10", bot(text, n))
        if msg:
            self.ota.heard(msg)

    def test_chase_flow(self):
        self.assertIsNone(self.ota.command("chase", "k7abc-6", "Hello from JN88"))
        self.assertTrue(self.sent[-1].startswith(b":OTA      :CHASE K7ABC-6 Hello from JN88{"))
        self.hear("Send a position report within 5 mins to chase K7ABC-6", 1)
        self.assertEqual((self.beacons, self.ota.chases["K7ABC-6"]["state"]), (1, "beacon"))
        self.hear("Send a position report within 5 mins to chase K7ABC-6", 2)
        self.assertEqual(self.beacons, 1)                # once per press
        self.hear("Now chasing K7ABC-6 DN40fb. aprsota.org/K7ABC/ops/3", 3)
        c = self.ota.chases["K7ABC-6"]
        self.assertEqual((c["state"], c["grid"], c["link"]),
                         ("chasing", "DN40fb", "https://aprsota.org/K7ABC/ops/3"))
        self.hear("DE K7ABC-6 QSL 73", 4)
        snap = self.ota.snapshot()
        self.assertEqual((snap["chases"], [w["call"] for w in snap["worked"]]), ([], ["K7ABC-6"]))

    def test_two_chases_qsl_goes_to_the_right_one(self):
        """CR149: chase DB1EPO-5, then DL7PJ-15 - DB1EPO's QSL is DB1EPO's, not DL7PJ's."""
        self.ota.command("chase", "DB1EPO-5")
        self.hear("Send a position report within 5 mins to chase DB1EPO-5", 1)
        self.clock.t += 120
        self.ota.command("chase", "DL7PJ-15")
        self.hear("Send a position report within 5 mins to chase DL7PJ-15", 2)
        self.assertEqual(self.beacons, 2)                # 2 min apart: a new report
        self.hear("Now chasing DB1EPO-5 JO31hg. aprsota.org/DB1EPO/ops/34", 3)
        self.hear("Now chasing DL7PJ-15 JN39jv. aprsota.org/DL7PJ/ops/897", 4)
        self.hear("DE DB1EPO-5 QSL tnx fer QSO 73", 5)
        snap = self.ota.snapshot()
        self.assertEqual([(c["call"], c["state"], c["link"]) for c in snap["chases"]],
                         [("DL7PJ-15", "chasing", "https://aprsota.org/DL7PJ/ops/897")])
        self.assertEqual([(w["call"], w["link"]) for w in snap["worked"]],
                         [("DB1EPO-5", "https://aprsota.org/DB1EPO/ops/34")])

    def test_second_chase_soon_shares_the_report(self):
        self.ota.command("chase", "DB1EPO-5")
        self.hear("Send a position report within 5 mins to chase DB1EPO-5", 1)
        self.clock.t += 20
        self.ota.command("chase", "DL7PJ")
        self.hear("Send a position report within 5 mins to chase DL7PJ-15", 2)   # bot adds the SSID
        self.assertEqual(self.beacons, 1)                # 20 s ago: the bot heard it already
        self.assertEqual(self.ota.chases["DL7PJ"]["state"], "beacon")

    def test_qsl_without_chase_is_kept(self):
        self.hear("DE K7ABC-6 QSL 73", 1)
        self.assertEqual([w["call"] for w in self.ota.snapshot()["worked"]], ["K7ABC-6"])

    def test_no_beacon_without_own_press(self):
        self.hear("Send a position report within 5 mins to chase K7ABC-6", 1)
        self.assertEqual(self.beacons, 0)                # spoofed or stale: nothing goes out
        self.ota.command("chase", "K7ABC-6")
        self.clock.t += ARM_SEC + 1
        self.hear("Send a position report within 5 mins to chase K7ABC-6", 2)
        self.assertEqual(self.beacons, 0)                # too late
        self.ota.command("host", "", "POTA OE-0123")
        self.hear("Send a position report within 5 mins to chase K7ABC-6", 3)
        self.assertEqual(self.beacons, 0)                # armed for host, not for chase
        self.hear("Send a position report within 5 mins to go on the air", 4)
        self.assertEqual((self.beacons, self.ota.host["state"]), (1, "beacon"))
        self.assertEqual(self.ota.chases["K7ABC-6"]["state"], "requested")   # its window is over
        self.hear("OE3GAS-10 is on the air in JN88ep.", 5)
        self.assertEqual(self.ota.host["state"], "on_air")

    def test_link_only_to_aprsota(self):
        self.ota.command("chase", "K7ABC-6")
        self.hear("Now chasing K7ABC-6 DN40fb. evil.example/x aprsota.org/K7ABC/ops/3", 1)
        self.assertEqual(self.ota.chases["K7ABC-6"]["link"], "https://aprsota.org/K7ABC/ops/3")
        self.clock.t += 61
        self.ota.command("chase", "K7ABC-6")
        self.hear("Now chasing K7ABC-6 DN40fb. evil.example/x", 2)
        self.assertEqual(self.ota.chases["K7ABC-6"]["link"], "")

    def test_cq_list_and_limits(self):
        self.assertIsNone(self.ota.command("cq"))
        self.hear("VK2JKB-7 9W3FAB-9 DL7PJ-7", 1)
        self.assertEqual(self.ota.ops, ["VK2JKB-7", "9W3FAB-9", "DL7PJ-7"])
        self.assertIn("allows it again", self.ota.command("cq"))   # 1 per 3 min
        self.clock.t += 181
        self.assertIsNone(self.ota.command("cq"))
        self.hear("No ops on the air. Send HOST to start one.", 2)
        self.assertEqual(self.ota.ops, [])

    def test_cq_list_in_parts(self):
        """CR158: a long ops list comes as "(1/2) ..." and "(2/2) ..."."""
        self.ota.command("cq")
        self.hear("(1/2) M1AFY-7 9W2KEY-12 LU2DGE-10 KR4EOD-7 XE3JCL-15 KE4PIC", 1)
        self.assertEqual(len(self.ota.ops), 6)
        self.assertEqual(self.ota.ops_note, "part 1 of 2 so far")
        self.hear("(2/2) 9W3FAB-9 DB1EPO-5 DL7PJ-15 PD3RON-5", 2)
        self.assertEqual(self.ota.ops, ["M1AFY-7", "9W2KEY-12", "LU2DGE-10", "KR4EOD-7", "XE3JCL-15", "KE4PIC",
                                        "9W3FAB-9", "DB1EPO-5", "DL7PJ-15", "PD3RON-5"])
        self.assertEqual(self.ota.ops_note, "")
        self.clock.t += 181                                       # a new CQ: parts start over
        self.ota.command("cq")
        self.hear("(2/2) OE3XYZ-7", 3)
        self.assertEqual(self.ota.ops, ["OE3XYZ-7"])

    def test_bad_input(self):
        self.assertIn("not a callsign", self.ota.command("chase", "K7ABC!"))
        self.assertEqual(self.ota.command("send", "", "\x07\x1b"), "no text")
        self.assertIn("plain characters", self.ota.command("send", "", "x" * 70))
        self.assertEqual(self.ota.command("rm -rf"), "unknown command")
        self.assertEqual(self.sent, [])
        self.assertIsNone(self.ota.command("send", "", "TIME {x"))     # CR151: { -> (
        self.assertTrue(self.sent[-1].startswith(b":OTA      :TIME (x{"))

    def test_timeout(self):
        self.ota.command("chase", "K7ABC-6")
        self.clock.t += ARM_SEC + 1
        self.assertTrue(self.ota.tick())
        self.assertEqual(self.ota.chases["K7ABC-6"]["state"], "timeout")


class CoreTests(unittest.TestCase):
    """The client core: heard frames reach the messenger, acks go out as UI frames."""

    def test_frame_to_us_is_acked_and_shown(self):
        import asyncio
        import tempfile
        from tests.test_tbclient import client_cfg
        from tbclient.core import APRS_TOCALL, ClientCore
        from tbclient.radio import RawFrame

        async def scenario():
            with tempfile.TemporaryDirectory() as tmp:
                core = ClientCore(client_cfg(tmp, link="telnet", locator="JN88EP"))
                out = []
                core._ui_frame = lambda dest, path, info: out.append((dest, path, info))
                self.assertIsNone(core.ota_act("ping", "", ""))
                self.assertEqual(out[-1], (APRS_TOCALL, ["WIDE2-1"], out[-1][2]))
                num = out[-1][2].split(b"{")[1].decode()
                core._on_frame(RawFrame("APMI04", "OE3XWJ-10", ["WIDE2-1"], 0x03,
                                        b"}OTA>APZ100,TCPIP,OE3XWJ-10*::OE3GAS   :PONG heard on RF{5",
                                        repeated=[False]))
                core._on_frame(RawFrame("APMI04", "OE3XWJ-10", [], 0x03,
                                        b"}OTA>APZ100,TCPIP,OE3XWJ-10*::OE3GAS   :ack" + num.encode(),
                                        repeated=[]))
                self.assertEqual(out[-1][2], b":OTA      :ack5")
                o = core.snapshot()["ota"]
                self.assertTrue(o["ping"]["rf"])
                self.assertEqual([h.get("state") for h in o["conv"] if h["way"] == "out"], ["acked"])
                self.assertIsNone(core.ota_act("beacon", "", ""))
                self.assertTrue(out[-1][2].startswith(b"=48"))      # from the locator

        asyncio.run(scenario())



class PersistTests(unittest.TestCase):
    """CR150: the OTA state over a restart; a new chase never touches Worked."""

    def make(self, clock, sent):
        m = am.Messenger(ME, lambda i: sent.append(i), now=clock)
        return OtaSession(m, lambda: None, now=clock)

    def test_round_trip(self):
        import json
        clock, sent = Clock(), []
        ota = self.make(clock, sent)
        ota.command("chase", "DB1EPO-5")
        ota.heard(ota.msg.heard("OE3XWJ-10", bot("DE DB1EPO-5 QSL tnx fer QSO 73", 1)))
        ota.command("chase", "DL7PJ-15")                     # not acked yet
        clock.t += 30
        data = json.loads(json.dumps(ota.dump()))           # as on disk
        clock.t += 60                                       # a quick restart
        sent2 = []
        ota2 = self.make(clock, sent2)
        ota2.load(data)
        self.assertEqual([w["call"] for w in ota2.worked], ["DB1EPO-5"])
        self.assertEqual(list(ota2.chases), ["DL7PJ-15"])
        self.assertFalse(ota2.chases["DL7PJ-15"]["armed"])  # no automatic report after a restart
        self.assertEqual(ota2.restored["unacked"], 2)       # neither CHASE was acked here
        clock.t += 6
        ota2.msg.tick()
        self.assertTrue(sent2 and sent2[-1].startswith(b":OTA      :CHASE DL7PJ-15{"))   # sent on

    def test_old_unacked_become_restart(self):
        clock, sent = Clock(), []
        ota = self.make(clock, sent)
        ota.command("ping")
        data = ota.dump()
        clock.t += am.RESUME_SEC + 1
        ota2 = self.make(clock, [])
        ota2.load(data)
        self.assertEqual(ota2.msg.history[-1]["state"], "restart")
        self.assertFalse(ota2.msg.tick())

    def test_bad_file_is_ignored(self):
        ota = self.make(Clock(), [])
        for bad in (None, [], {"v": 99}, {"v": 1, "chases": "x", "worked": [1, "a"], "msg": []}):
            ota.load(bad)
        self.assertEqual(ota.worked, [])

    def test_chase_again_keeps_worked(self):
        clock, sent = Clock(), []
        ota = self.make(clock, sent)
        ota.command("chase", "DB1EPO-5")
        ota.heard(ota.msg.heard("OE3XWJ-10", bot("DE DB1EPO-5 QSL 73", 1)))
        clock.t += 61
        ota.command("chase", "DB1EPO-5")
        snap = ota.snapshot()
        self.assertEqual(([c["call"] for c in snap["chases"]], [w["call"] for w in snap["worked"]]),
                         (["DB1EPO-5"], ["DB1EPO-5"]))


class CallbookTests(unittest.TestCase):
    """CR150: callbook lookups - only name, QTH, locator, country are kept."""

    HAMQTH = {"callsign": "DL7PJ", "nick": "Peter", "name": "Peter Example", "qth": "Meulenwald",
              "country": "Germany", "email": "x@example.org", "birthYear": 1960,
              "location": {"lat": 50.1, "lon": 6.6, "grid": "JN39JV"},
              "address": {"street": ["Secret 1"], "city": "Somewhere"}}

    def test_parse_hamqth_keeps_four_fields(self):
        from tbclient.callbook import parse_hamqth
        r = parse_hamqth(self.HAMQTH)
        self.assertEqual(r, {"name": "Peter", "qth": "Meulenwald", "grid": "JN39JV", "country": "Germany"})
        hidden = parse_hamqth({**self.HAMQTH, "nick": None, "name": None, "location": {"grid": "<b>"}})
        self.assertEqual((hidden["name"], hidden["grid"]), ("", ""))

    def test_parse_qrz(self):
        from tbclient.callbook import parse_qrz
        xml = (b'<?xml version="1.0"?><QRZDatabase version="1.34" xmlns="http://xmldata.qrz.com">'
               b"<Callsign><call>OK2MIT</call><fname>MICHAL J</fname><addr1>street</addr1>"
               b"<addr2>Praha</addr2><grid>JO70fd</grid><country>Czech Republic</country>"
               b"</Callsign><Session><Key>k</Key></Session></QRZDatabase>")
        self.assertEqual(parse_qrz(xml), {"name": "Michal", "qth": "Praha", "grid": "JO70fd",
                                          "country": "Czech Republic"})

    def test_base_and_cache(self):
        import asyncio
        import tempfile
        from pathlib import Path
        from tbclient.callbook import Callbook, base
        self.assertEqual((base("OE3GAS-10"), base("OE/DL7PJ/P"), base("dl7pj-15")),
                         ("OE3GAS", "DL7PJ", "DL7PJ"))

        async def scenario():
            with tempfile.TemporaryDirectory() as tmp:
                cb = Callbook("hamqth", Path(tmp) / "cb.json", key="hqk_x")
                asked = []
                cb._lookup = lambda c: asked.append(c) or ({"name": "Peter", "qth": "", "grid": "", "country": ""}
                                                           if c == "DL7PJ" else None)
                cb.want("DL7PJ-15")
                cb.want("DL7PJ-9")                       # the same station: once
                cb.want("NOCALL!")
                task = asyncio.ensure_future(cb.run(lambda: None))
                cb.want("XX9XX")
                for _ in range(100):
                    await asyncio.sleep(0.05)
                    if len(asked) == 2:
                        break
                task.cancel()
                self.assertEqual(asked, ["DL7PJ", "XX9XX"])
                self.assertEqual(cb.get("DL7PJ-15")["name"], "Peter")
                self.assertIsNone(cb.get("XX9XX"))       # not found: remembered as a miss
                cb.want("XX9XX")
                self.assertEqual(cb.queue, [])           # not asked again for a week
                again = Callbook("hamqth", Path(tmp) / "cb.json", key="hqk_x")
                self.assertEqual(again.get("DL7PJ")["name"], "Peter")   # from the file

        asyncio.run(scenario())

    def test_adif_gets_name(self):
        from prcore import connlog
        row = {"call": "DL7PJ-15", "start": "2026-12-19T18:45:00Z", "end": "2026-12-19T18:50:00Z"}
        out = connlog.to_adif([row], "OE3GAS-10", "TBClient", "x",
                              names={"DL7PJ": {"name": "Jürgen", "qth": "Köln", "grid": "JO30"}})
        self.assertIn("<NAME:6>Jurgen", out)
        self.assertIn("<QTH:4>Koln", out)
        self.assertIn("<GRIDSQUARE:4>JO30", out)


if __name__ == "__main__":
    unittest.main()
