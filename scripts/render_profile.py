"""Render public profile assets. No raw API responses or credentials are persisted."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ASSETS = Path('assets')
TODAY = datetime.now(timezone.utc).date()
COLORS = ['#168a85', '#5387e6', '#a078cf', '#d98b36', '#d16b80', '#8895a6']
QUERY = '''query($login:String!, $after:String, $privacy:RepositoryPrivacy) {
  user(login:$login) {
    contributionsCollection {
      contributionCalendar {totalContributions weeks {contributionDays {date contributionCount}}}
    }
    repositories(first:30, after:$after, ownerAffiliations:OWNER, isFork:false, privacy:$privacy) {
      pageInfo {endCursor hasNextPage}
      nodes {stargazerCount languages(first:100) {totalCount edges {size node {name}}}}
    }
  }
}'''


def request(url, token, body=None):
    if not token:
        raise ValueError('missing token')
    headers = {'Authorization': 'Bearer ' + token, 'User-Agent': 'profile-svg',
               'Accept': 'application/json', 'Content-Type': 'application/json'}
    req = Request(url, json.dumps(body).encode() if body else None, headers)
    with urlopen(req, timeout=25) as response:
        return json.load(response)


def github():
    private = os.getenv('PROFILE_GH_TOKEN')
    token = private or os.getenv('GH_TOKEN')
    variables = dict(login=os.environ['GITHUB_REPOSITORY_OWNER'], after=None,
                     privacy=None if private else 'PUBLIC')
    langs = Counter()
    stars = repos = 0
    while True:
        result = request('https://api.github.com/graphql', token,
                         dict(query=QUERY, variables=variables))
        if result.get('errors'):
            raise ValueError('GraphQL returned errors')
        user = result['data']['user']
        page = user['repositories']
        for repo in page['nodes']:
            repos += 1
            stars += repo['stargazerCount']
            languages = repo['languages']
            if languages['totalCount'] != len(languages['edges']):
                raise ValueError('incomplete language data')
            for edge in languages['edges']:
                langs[edge['node']['name']] += edge['size']
        if not page['pageInfo']['hasNextPage']:
            break
        variables['after'] = page['pageInfo']['endCursor']
    grid = user['contributionsCollection']['contributionCalendar']
    days = {date.fromisoformat(d['date']): d['contributionCount']
            for w in grid['weeks'] for d in w['contributionDays']}
    if not days or sum(days.values()) != grid['totalContributions']:
        raise ValueError('incomplete contribution calendar')
    end = max(days)
    weeks = [sum(days.get(end - timedelta(days=i), 0) for i in range(n+6, n-1, -1))
             for n in range(357, -1, -7)]
    scope = '已授权' if private else '公开'
    return card('GitHub', f'{min(days)} — {end}',
                [('总贡献', sum(days.values())), ('活跃天数', sum(v > 0 for v in days.values())),
                 (scope + '仓库', repos), ('Stars', stars)],
                '每周贡献 · 最近 52 周', weeks, '52 周前', '本周',
                f'语言占比 · 自有{scope}仓库，按代码字节计，排除 Fork', langs)


def stats(period, waits=(0, 5, 15)):
    url = 'https://api.wakatime.com/api/v1/users/current/stats/' + period
    for wait in waits:
        if wait:
            time.sleep(wait)
        data = request(url, os.getenv('WAKATIME_API_KEY'))['data']
        if data and data.get('is_up_to_date', True) and not data.get('is_already_updating'):
            return data
    raise ValueError('stats still updating')


def month_keys(today):
    end = today.year * 12 + today.month - 1
    return [f'{m//12}-{m%12+1:02d}' for m in range(end-12, end)]


def hours(seconds):
    return f'{seconds/3600:,.1f} h'


def waka():
    lifetime = stats('all_time')
    recent = stats('last_30_days')
    langs = Counter()
    for item in recent['languages']:
        if item['name'] != 'Other':
            langs[item['name']] += item['total_seconds']
    months = month_keys(TODAY)
    trend = [None] * len(months)
    pending = set(range(len(months)))
    for delay in (0, 15, 30):
        if not pending:
            break
        if delay:
            time.sleep(delay)
        for i in sorted(pending):
            time.sleep(3)
            try:
                trend[i] = stats(months[i], waits=(0,))['total_seconds'] / 3600
            except (KeyError, OSError, ValueError) as err:
                transient = isinstance(err, (ValueError, OSError))
                if isinstance(err, HTTPError):
                    transient = err.code == 429 or err.code >= 500
                if transient and delay != 30:
                    continue
                print(f'::warning::{months[i]} unavailable: {type(err).__name__} {getattr(err, "code", "")}')
            pending.remove(i)
    if all(v is None for v in trend):
        trend = []
    return card('WakaTime', '统计截至 ' + date.fromisoformat(recent['end'][:10]).isoformat(),
                [('累计时长', hours(lifetime['total_seconds'])),
                 ('近 30 天', hours(recent['total_seconds'])),
                 ('日均 · 30 天', hours(recent['total_seconds']/30))],
                '每月编程时长 · 最近 12 个完整月', trend, months[0], months[-1],
                '语言占比 · 最近 30 天，按记录时长计，排除 Other', langs)


def card(title, subtitle, metrics, trend_title, trend, start, end, label, langs):
    height = 350 if trend else 214
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="{height}" viewBox="0 0 820 {height}" role="img">
<title>{escape(title + ' · ' + subtitle)}</title>
<style>text{{font-family:system-ui,sans-serif;fill:#1f303f;font-variant-numeric:tabular-nums}}
.sub{{fill:#58697b}}.panel{{fill:#fff;stroke:#d7dfe6}}.line{{stroke:#e3e8ed}}
@media(prefers-color-scheme:dark){{text{{fill:#e6edf3}}.sub{{fill:#a2afbf}}.panel{{fill:#0d1117;stroke:#30363d}}.line{{stroke:#30363d}}}}</style>
<rect class="panel" x="1" y="1" rx="15" width="818" height="{height-2}"/>''']

    def text(x, y, value, size=14, bold=False, right=False):
        anchor = 'end' if right else 'start'
        style = 'font-weight="650"' if bold else 'class="sub"'
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" {style} text-anchor="{anchor}">{escape(str(value))}</text>')

    text(28, 36, title, 21, True)
    text(792, 35, subtitle, right=True)
    for i, (key, value) in enumerate(metrics):
        x = 28 + i * (764 // len(metrics))
        text(x, 68, key)
        text(x, 99, f'{value:,}' if isinstance(value, int) else value, 26, True)
    if trend:
        text(28, 136, trend_title, 14, True)
        peak = max(v for v in trend if v is not None)
        text(792, 136, f'峰值 {peak:,.1f} h' if title == 'WakaTime' else f'峰值 {peak:,} 次', right=True)
        width = 764 / len(trend)
        for i, v in enumerate(trend):
            if v is None:
                text(round(28 + width * (i + .5)), 206, '—', 12)
                continue
            h = 67 * v / (peak or 1)
            x = 28 + width * (i + .1)
            color = '#168a85' if title == 'GitHub' else '#5387e6'
            parts.append(f'<rect x="{x:.2f}" y="{218-h:.2f}" width="{width*.8:.2f}" height="{h:.2f}" rx="2" fill="{color}"><title>{v:,.1f}</title></rect>')
        parts.append('<path class="line" d="M28 219H792"/>')
        text(28, 239, start, 12)
        text(792, 239, end, 12, right=True)
    y = height - 76
    text(28, y, label, 14, True)
    total = sum(langs.values())
    top = langs.most_common(5)
    rest = total - sum(v for _, v in top)
    if rest:
        top.append(('其余', rest))
    if not total:
        text(28, y+40, '暂无语言记录')
    else:
        x = 28
        for i, (name, value) in enumerate(top):
            w = 764 * value / total
            parts.append(f'<rect x="{x:.2f}" y="{y+14}" width="{w:.2f}" height="10" fill="{COLORS[i]}"/>')
            x += w
            lx = 32 + i * (764 // len(top))
            parts.append(f'<circle cx="{lx}" cy="{y+47}" r="4" fill="{COLORS[i]}"/>')
            short = name if len(name) <= 10 else name[:9] + '…'
            share = '<0.1%' if value/total < .001 else f'{value/total:.1%}'
            text(lx+9, y+51, f'{short} {share}', 12)
    return '\n'.join(parts + ['</svg>\n'])


def save(name, svg):
    if ET.fromstring(svg).tag != '{http://www.w3.org/2000/svg}svg':
        raise ValueError('not an SVG')
    path = ASSETS / (name + '.svg')
    temp = path.with_suffix('.tmp')
    temp.write_text(svg, encoding='utf-8')
    temp.replace(path)


if __name__ == '__main__':
    name = sys.argv[1]
    try:
        save(name, {'github': github, 'waka': waka}[name]())
    except Exception as err:
        # Do not log response bodies, private repository names or request headers.
        sys.exit(f'{name}: {type(err).__name__} {getattr(err, "code", "")}; keeping previous card')
