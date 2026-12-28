import unittest
import xml.dom.minidom
from datetime import date, timedelta

import year_wheel as yw


def year(count, end=date(2026, 12, 28)):
    """A GitHub-shaped calendar: Sunday-first weeks, both ends partial."""
    days = [end - timedelta(n) for n in range(365, -1, -1)]
    weeks = []
    for d in days:
        weekday = (d.weekday() + 1) % 7
        if not weeks or weekday == 0:
            weeks.append([])
        weeks[-1].append((d.isoformat(), weekday, count(d)))
    return weeks


class YearWheel(unittest.TestCase):
    def draw(self, weeks, total=0):
        for theme in yw.THEMES:
            svg = yw.render(total, weeks, theme)
            xml.dom.minidom.parseString(svg)
            self.assertNotIn('nan', svg)
        return svg

    def test_levels(self):
        self.assertEqual([yw.level(c, 100) for c in (0, 1, 100)], [0, 1, 4])

    def test_empty_year_and_new_account(self):
        self.assertNotIn(yw.THEMES['dark']['best'], self.draw(year(lambda d: 0)))
        self.draw([])

    def test_every_month_length_and_54_weeks(self):
        for n in range(0, 800, 37):
            self.draw(year(lambda d: d.day, date(2028, 12, 31) - timedelta(n)), 12345678)

    def test_only_one_best_day(self):
        svg = self.draw(year(lambda d: 5))
        # one bar top plus the characters of the "best day 5" caption, spaces excluded
        self.assertEqual(svg.count(f'fill="{yw.THEMES["dark"]["best"]}"'), 1 + len('bestday5'))

    def test_stays_inside_the_canvas(self):
        for angle in range(0, 360, 5):
            r = yw.INNER + 7 * yw.RING
            x, y = yw.project(r * yw.cos(yw.radians(angle)), r * yw.sin(yw.radians(angle)), yw.BAR + 3)
            self.assertTrue(0 < x < yw.W and 0 < y < yw.H, (angle, x, y))
            x, y = yw.project((r + 20) * yw.cos(yw.radians(angle)), (r + 20) * yw.sin(yw.radians(angle)))
            self.assertTrue(16 < x < yw.W - 16 and 16 < y < yw.H - 5, ('label', angle, x, y))


if __name__ == '__main__':
    unittest.main()
