#!/usr/bin/env python3
"""Tests for the digest's benign theme-music classification: python3 ops/test_daily_digest.py"""
import importlib.util, os, unittest
from datetime import datetime

spec = importlib.util.spec_from_file_location("digest", os.path.join(os.path.dirname(os.path.abspath(__file__)), "daily-digest.py"))
digest = importlib.util.module_from_spec(spec); spec.loader.exec_module(digest)

THEME = ("/config/Library/Application Support/Plex Media Server/Metadata/TV Shows/4/3967d71d9d321ea46db191e55ebb272ff776101"
         ".bundle/Contents/_combined/themes/tv.plex.agents.series_3f5e3de2b54b288998ad424f812d424ae3bdd96b")
TS = datetime(2026, 12, 18, 18, 7, 31).astimezone()


def reject(path=THEME, out="libmp3lame", extra=()):
    return {"event": "reject", "ts": TS.strftime("%Y-%m-%dT%H:%M:%S%z"), "reason": "path not allowed: " + path[:120],
            "argv": ["-codec:0", "mp3", "-i", path, "-codec:0", out] + list(extra) + ["chunk-%05d"]}


def fallback(path=THEME, time="18:07:31"):
    return ("2026-12-18T%s pid=154928 FALLBACK: runner said 'rejected: path not allowed: %s', using local software transcoder"
            % (time, path[:120]))[:240]


class ThemeRejects(unittest.TestCase):
    def test_reject_and_its_fallback_are_benign(self):
        others, fb, benign = digest.split_theme_rejects([reject()], [fallback()])
        self.assertEqual((others, fb, len(benign)), ([], [], 1))

    def test_one_reject_covers_only_one_fallback(self):
        _, fb, _ = digest.split_theme_rejects([reject()], [fallback(), fallback()])
        self.assertEqual(len(fb), 1)

    def test_unrelated_fallbacks_stay(self):
        lines = ["2026-12-18T18:07:31 pid=1 FALLBACK: runner said 'busy', using local software transcoder",
                 fallback(time="19:00:00")]
        _, fb, _ = digest.split_theme_rejects([reject()], lines)
        self.assertEqual(fb, lines)

    def test_other_rejects_stay(self):
        cases = [reject(path="/config/Library/Application Support/Plex Media Server/Preferences.xml"),
                 reject(path=THEME.replace("/themes/", "/posters/")),
                 reject(out="h264_videotoolbox"),
                 reject(extra=["/etc/passwd"]),
                 dict(reject(), reason="url not allowed: http://example.com"),
                 {"event": "auth_fail", "ts": reject()["ts"]}]
        others, _, benign = digest.split_theme_rejects(cases, [])
        self.assertEqual((others, benign), (cases, []))


if __name__ == "__main__":
    unittest.main()
