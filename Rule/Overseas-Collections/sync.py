import argparse
import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASE = 'https://ruleset.skk.moe/List/non_ip'
SOURCES = {
    'stream': ('Stream Services: All', 230, ('youtube.com', 'disneyplus.com', 'twitch.tv', 'tiktok.com', 'spotify.com', 'netflix.com')),
    'global': ('General Global Services', 950, ('x.com', 'reddit.com', 'instagram.com', 'facebook.com', 'discord.com', 'github.com')),
}
DOMAIN = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*', re.I | re.ASCII)
KEYWORD = re.compile(r'[a-z0-9._-]+', re.I | re.ASCII)
OTHER = re.compile(r'[^,\x00-\x1f\x7f]{1,400}')
APPLE_DIRECT = ('apple.com', 'icloud.com', 'icloud.com.cn', 'icloud-content.com', 'apple-cloudkit.com')


def matches(host, rules):
    return any((kind == 'DOMAIN' and host == value)
               or (kind == 'DOMAIN-SUFFIX' and (host == value or host.endswith('.' + value)))
               or (kind == 'DOMAIN-KEYWORD' and value in host) for kind, value in rules)


def verify_routing(stream, global_rules):
    order = (
        ('DIRECT', [('DOMAIN-SUFFIX', domain) for domain in APPLE_DIRECT]),
        ('国际媒体', stream),
        ('Gobal', global_rules),
    )
    cases = {
        'www.youtube.com': '国际媒体',
        'www.disneyplus.com': '国际媒体',
        'www.instagram.com': 'Gobal',
        'www.reddit.com': 'Gobal',
        'x.com': 'Gobal',
        'www.icloud.com': 'DIRECT',
        'api.apple-cloudkit.com': 'DIRECT',
        'hls.itunes.apple.com': 'DIRECT',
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


def sync(cache):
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
            destination = ROOT / 'dist' / f'{name}.list'
            if destination.exists():
                before = len(verify(name, destination.read_bytes()))
                if not 0.65 * before <= count <= 1.60 * before:
                    raise ValueError(f'{name}: change in size needs review ({before} → {count})')
            candidates.append((destination, data, count))
    verify_routing(parsed['stream'], parsed['global'])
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
    sync(parser.parse_args().cache)
