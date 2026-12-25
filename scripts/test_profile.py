import unittest
from unittest.mock import patch
import render_profile as p


class ProfileTest(unittest.TestCase):
    def test_month_boundaries(self):
        months = p.month_keys(p.date(2026, 1, 1))
        self.assertEqual(months, [f'2025-{m:02}' for m in range(1, 13)])

    @patch.dict(p.os.environ, {'GITHUB_REPOSITORY_OWNER': 'demo', 'PROFILE_GH_TOKEN': ''})
    @patch.object(p, 'request')
    def test_paging_and_privacy(self, fetch):
        def page(cursor):
            return {'data': {'user': {
                'contributionsCollection': {'contributionCalendar': {'totalContributions': 9,
                    'weeks': [{'contributionDays': [{'date': '2026-01-01', 'contributionCount': 9}]}]}},
                'repositories': {'pageInfo': {'endCursor': cursor, 'hasNextPage': bool(cursor)},
                    'nodes': [{'stargazerCount': 8, 'languages': {'totalCount': 0, 'edges': []}}]}}}}
        fetch.side_effect = [page('cursor'), page(None)]
        svg = p.github()
        self.assertIn('>16<', svg)
        self.assertIn('暂无语言记录', svg)
        self.assertEqual(fetch.call_args.args[2]['variables']['privacy'], 'PUBLIC')

    @patch.object(p.time, 'sleep')
    @patch.object(p, 'stats')
    def test_waka(self, stats, sleep):
        data = {'end': '2026-12-23T23:59:59Z', 'total_seconds': 36000,
                'languages': [{'name': 'A&B', 'total_seconds': 36000}], 'projects': ['SECRET']}
        data['languages'].append({'name': 'Other', 'total_seconds': 80000})
        stats.return_value = data
        svg = p.waka()
        p.ET.fromstring(svg)
        self.assertIn('A&amp;B 100.0%', svg)
        self.assertNotIn('SECRET', svg)
        self.assertIn('12 个完整月', svg)
        stats.side_effect = [data, data, OSError()] + [data] * 11 + [data]
        self.assertNotIn(">—</text>", p.waka())
        stats.side_effect = [data, data, OSError()] + [data] * 11 + [OSError()] * 2
        with patch("builtins.print"):
            self.assertIn(">—</text>", p.waka())
        stats.side_effect = [data, data] + [OSError()] * 36
        with patch("builtins.print"):
            self.assertNotIn("12 个完整月", p.waka())

    @patch.object(p.time, 'sleep')
    @patch.object(p, 'request')
    def test_stale(self, fetch, sleep):
        fetch.return_value = {'data': {'is_up_to_date': False}}
        with self.assertRaises(ValueError):
            p.stats('all_time')
        self.assertEqual(fetch.call_count, 3)
