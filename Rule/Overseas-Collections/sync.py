import argparse
import re
import subprocess
import tempfile
from pathlib import Path

from games import build_games, load_downloads


ROOT = Path(__file__).resolve().parent
BASE = 'https://ruleset.skk.moe/List/non_ip'
SOURCES = {
    'stream': ('Stream Services: All', 230, ('youtube.com', 'disneyplus.com', 'twitch.tv', 'tiktok.com', 'spotify.com', 'netflix.com')),
    'global': ('General Global Services', 950, ('x.com', 'reddit.com', 'instagram.com', 'facebook.com', 'discord.com', 'github.com')),
    'ai': ('AIGC Domains', 40, ('chatgpt.com', 'claude.ai', 'gemini.google.com', 'perplexity.ai', 'grok.com')),
}
DOMAIN = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*', re.I | re.ASCII)
KEYWORD = re.compile(r'[a-z0-9._-]+', re.I | re.ASCII)
OTHER = re.compile(r'[^,\x00-\x1f\x7f]{1,400}')
APPLE_DIRECT = ('apple.com', 'icloud.com', 'icloud.com.cn', 'icloud-content.com', 'apple-cloudkit.com')


def matches(host, rules):
    return any((kind == 'DOMAIN' and host == value)
               or (kind == 'DOMAIN-SUFFIX' and (host == value or host.endswith('.' + value)))
               or (kind == 'DOMAIN-KEYWORD' and value in host) for kind, value in rules)


def verify_routing(stream, global_rules, ai, games, downloads):
    order = (
        ('Apple/DIRECT', [('DOMAIN-SUFFIX', domain) for domain in APPLE_DIRECT]),
        ('DIRECT', downloads),
        ('Github/日本', [('DOMAIN', 'api.github.com')]),
        ('OpenAI/日本', ai),
        ('Steam', games),
        ('国际媒体', stream),
        ('Gobal', global_rules),
    )
    cases = {
        'www.youtube.com': '国际媒体',
        'www.disneyplus.com': '国际媒体',
        'www.instagram.com': 'Gobal',
        'www.reddit.com': 'Gobal',
        'x.com': 'Gobal',
        'www.icloud.com': 'Apple/DIRECT',
        'api.apple-cloudkit.com': 'Apple/DIRECT',
        'hls.itunes.apple.com': 'Apple/DIRECT',
        'courier.push.apple.com': 'Apple/DIRECT',
        'api.github.com': 'Github/日本',
        'chatgpt.com': 'OpenAI/日本',
        'api.openai.com': 'OpenAI/日本',
        'claude.ai': 'OpenAI/日本',
        'gemini.google.com': 'OpenAI/日本',
        'grok.com': 'OpenAI/日本',
        'www.perplexity.ai': 'OpenAI/日本',
        'api.mistral.ai': 'OpenAI/日本',
        'huggingface.co': 'OpenAI/日本',
        'copilot.microsoft.com': 'OpenAI/日本',
        'www.cursor.com': 'OpenAI/日本',
        'www.midjourney.com': 'OpenAI/日本',
        'store.steampowered.com': 'Steam',
        'store.playstation.com': 'Steam',
        'www.nintendo.com': 'Steam',
        'cache1-fra1.steamcontent.com': 'DIRECT',
        'cdn-ali.content.steamchina.com': 'DIRECT',
        'steampipe.akamaized.net': 'DIRECT',
        'gs2.ww.prod.dl.playstation.net': 'DIRECT',
        'a.cdn.nintendo.net': 'DIRECT',
        'atum.hac.lp1.d4c.nintendo.net': 'DIRECT',
        'atum.hac.p01.d4c.nintendo.net': 'DIRECT',
        'bugyo.hac.lp1.eshop.nintendo.net': 'Steam',
        'ccs.wup.eshop.nintendo.net': 'DIRECT',
        'dist.blizzard.com': 'DIRECT',
        'gog-cdn-fastly.gog.com': 'DIRECT',
        'gamedownloads-rockstargames-com.akamaized.net': 'DIRECT',
        'connect.ubisoft.com': 'Steam',
        'www.battle.net': 'Steam',
        'www.gog.com': 'Steam',
        'socialclub.rockstargames.com': 'Steam',
        'www.cdprojektred.com': 'Steam',
        'www.microsoft.com': 'NEXT',
        'chat.deepseek.com': 'NEXT',
        'routing-regression.invalid': 'NEXT',
    }
    for host, expected in cases.items():
        actual = next((policy for policy, rules in order if matches(host, rules)), 'NEXT')
        if actual != expected:
            raise ValueError(f'Routing regression: {host}: expected {expected}, got {actual}')
        print(f'Routing check: {host} → {actual}')


def verify(name, data):
    title, minimum, required = SOURCES[name]
    text = data.decode('utf-8')
    if f'# Sukka\'s Ruleset - {title}' not in text.splitlines() or '# License: AGPL 3.0' not in text.splitlines():
        raise ValueError(f'{name}: unexpected source or license banner')
    count_header = re.search(r'^# Size: (\d+)$', text, re.M)
    if not text.rstrip().endswith('################## EOF ##################') or count_header is None:
        raise ValueError(f'{name}: incomplete or unexpected list')
    rules = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        kind, _, value = line.strip().partition(',')
        if name == 'ai' and kind == 'URL-REGEX' and value and ',' not in value:
            re.compile(value)
            rules.append((kind, value))
            continue
        pattern = DOMAIN if kind in {'DOMAIN', 'DOMAIN-SUFFIX'} else KEYWORD if kind == 'DOMAIN-KEYWORD' else OTHER
        if kind not in {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'USER-AGENT', 'PROCESS-NAME'} or not pattern.fullmatch(value):
            raise ValueError(f'{name}:{number}: rule is not a supported Surge entry')
        rules.append((kind, value.lower()))
    if not minimum <= len(rules) <= 8000 or int(count_header[1]) != len(rules):
        raise ValueError(f'{name}: invalid rule count ({len(rules)})')
    for host in required:
        if not matches(host, rules):
            raise ValueError(f'{name}: lost coverage for {host}')
    return rules


def build_ai(upstream):
    custom = []
    for line in (ROOT / 'custom-ai.list').read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        kind, _, value = line.partition(',')
        if kind not in {'DOMAIN', 'DOMAIN-SUFFIX'} or not DOMAIN.fullmatch(value) or '.' not in value:
            raise ValueError(f'Invalid custom AI rule: {line}')
        custom.append((kind, value.lower()))
    rules = list(dict.fromkeys((kind, value) for kind, value in custom + upstream
                              if kind in {'DOMAIN', 'DOMAIN-SUFFIX'} and value not in {
                                  'api.github.com', '7h15.rul353t.1s.m4d3.by.sukk4w.skk.moe'}))
    if not 65 <= len(rules) <= 2000:
        raise ValueError(f'AI: unexpected output count ({len(rules)})')
    return rules


def sync(cache, game_cache=None):
    candidates = []
    parsed = {}
    with tempfile.TemporaryDirectory() as directory:
        for name in SOURCES:
            temp = Path(directory) / f'{name}.conf'
            if cache is None:
                subprocess.run(['curl', '--fail', '--silent', '--show-error', '--proto', '=https', '--retry', '2',
                                '--connect-timeout', '10', '--max-time', '30', '--max-filesize', '1000000',
                                '-o', str(temp), f'{BASE}/{name}.conf'], check=True)
            data = (cache / temp.name if cache else temp).read_bytes()
            parsed[name] = verify(name, data)
            count = len(parsed[name])
            destination = ROOT / ('sources/ai.conf' if name == 'ai' else f'dist/{name}.list')
            if destination.exists():
                before = len(verify(name, destination.read_bytes()))
                if not 0.65 * before <= count <= 1.60 * before:
                    raise ValueError(f'{name}: change in size needs review ({before} → {count})')
            candidates.append((destination, data, count))
    ai = build_ai(parsed['ai'])
    games = build_games(game_cache, DOMAIN, matches)
    downloads = load_downloads(ROOT / 'game-downloads.list', DOMAIN)
    verify_routing(parsed['stream'], parsed['global'], ai, games, downloads)
    ai_lines = ['# Surge: overseas AI domains (2026-12-02 edition)',
                '# Generated from SukkaW/Surge and custom-ai.list; do not edit.',
                '# Source: https://ruleset.skk.moe/List/non_ip/ai.conf',
                '# AGPL-3.0; see ../LICENSE and ../sources/ai.conf.',
                *[f'{kind},{value}' for kind, value in ai]]
    candidates.append((ROOT / 'dist/ai.list', ('\n'.join(ai_lines) + '\n').encode(), len(ai)))
    games_data = ('\n'.join(f'{kind},{value}' for kind, value in games) + '\n').encode()
    candidates.append((ROOT / 'dist/games.list', games_data, len(games)))
    for destination, data, count in candidates:
        destination.parent.mkdir(parents=True, exist_ok=True)
        updated = not destination.exists() or destination.read_bytes() != data
        if updated:
            temp = destination.with_suffix('.tmp')
            temp.write_bytes(data)
            temp.replace(destination)
        print(f'{destination.name}: {count} rules; {"changed" if updated else "unchanged"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', type=Path, help='Use local upstream snapshots for verification')
    parser.add_argument('--game-cache', type=Path, help='Use local game source snapshots for verification')
    args = parser.parse_args()
    sync(args.cache, args.game_cache)
