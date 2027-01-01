import importlib.util
import json
from datetime import date
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
import xml.etree.ElementTree as ET

path = Path(__file__).resolve().parents[1] / "tools" / "build_commit_clock.py"
spec = importlib.util.spec_from_file_location("clock", path)
clock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clock)


class ClockTests(TestCase):
    def test_month_ranges(self):
        dates = clock.month_ranges(date(2027, 1, 1))
        self.assertEqual(len(dates), 12)
        self.assertEqual(dates[0], (date(2026, 2, 1), date(2026, 2, 28)))
        self.assertEqual(dates[-1], (date(2027, 1, 1), date(2027, 1, 1)))
        leap = clock.month_ranges(date(2024, 3, 12))
        self.assertEqual(leap[-2], (date(2024, 2, 1), date(2024, 2, 29)))

    def test_svg_accuracy_and_animation(self):
        dates = clock.month_ranges(date(2027, 1, 1))
        counts = [1, 0, 100, 45, 1, 3, 5, 7, 8, 9, 55, 11]
        for theme in clock.THEMES:
            svg = clock.make_svg(dates, counts, theme, "MSpider3", date(2027, 1, 1))
            root = ET.fromstring(svg)
            ns = {"svg": "http://www.w3.org/2000/svg"}
            self.assertIn(f"{sum(counts):,} public commits", root.find("svg:title", ns).text)
            self.assertIsNotNone(root.find(".//svg:animateTransform", ns))
            self.assertIn("prefers-reduced-motion", svg)
            self.assertIn("Apr 2026: 100 commits", svg)

    def test_placeholder_no_fake_count(self):
        svg = clock.make_svg(clock.month_ranges(date(2027, 1, 1)), None, "night", "MSpider3", date(2027, 1, 1))
        self.assertIn("data pending", svg)
        self.assertIn("Awaiting first data refresh", svg)
        self.assertNotIn("0 public commits", svg)

    def test_api_count_and_public_filter(self):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self):
                return json.dumps({"total_count": 214, "incomplete_results": False}).encode()
        with patch.object(clock, "urlopen", return_value=Response()) as request:
            result = clock.count_month("MSpider3", date(2026, 12, 1), date(2026, 12, 31), "test-token")
            self.assertEqual(result, 214)
            url = request.call_args.args[0].full_url
            self.assertIn("is%3Apublic", url)
            self.assertIn("author%3AMSpider3", url)

    def test_incomplete_api_does_not_publish(self):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self):
                return b'{"total_count": 23, "incomplete_results": true}'
        with patch.object(clock, "urlopen", return_value=Response()), patch.object(clock.time, "sleep"):
            with self.assertRaises(RuntimeError):
                clock.count_month("MSpider3", date(2026, 12, 1), date(2026, 12, 31), "token")


if __name__ == "__main__":
    main()
