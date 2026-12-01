from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
UPSTREAM = 'https://raw.githubusercontent.com/v2fly/domain-list-community/master/data'
SOURCES = {
    'steam': (30, 'store.steampowered.com'),
    'playstation': (5, 'store.playstation.com'),
    'nintendo': (45, 'www.nintendo.com'),
    'ubisoft': (10, 'connect.ubisoft.com'),
    'blizzard': (20, 'www.battle.net'),
    'gog': (5, 'www.gog.com'),
    'rockstar': (5, 'socialclub.rockstargames.com'),
}
ALLOWED_SHARED_SUFFIXES = {'playstation'}
SHARED_DOMAINS = {'amazonaws.com', 'akamaihd.net', 'akamaized.net', 'cloudfront.net', 'azureedge.net', 'myqcloud.com'}


def load_downloads(path, domain_pattern):
    rules = []
    for line in path.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        kind, _, host = line.partition(',')
        if kind not in {'DOMAIN', 'DOMAIN-SUFFIX'} or not domain_pattern.fullmatch(host) or '.' not in host or host in SHARED_DOMAINS:
            raise ValueError(f'Unexpected game-download rule: {line}')
        rules.append((kind, host))
    return rules


def parse_source(data, domain_pattern):
    rules = []
    for line in data.decode('utf-8').splitlines():
        tokens = line.split('#', 1)[0].split()
        if not tokens:
            continue
        entry, *attributes = tokens
        if any(not attr.startswith('@') for attr in attributes):
            raise ValueError(f'Unsupported game attributes: {line}')
        if {'@cn', '@ads', '@telemetry'}.intersection(attributes):
            continue
        mode, separator, host = entry.partition(':')
        if separator and mode not in {'domain', 'full'}:
            raise ValueError(f'Unsupported game entry: {entry}')
        host = (host if separator else entry).lower()
        if not domain_pattern.fullmatch(host) or ('.' not in host and host not in ALLOWED_SHARED_SUFFIXES) or host in SHARED_DOMAINS:
            raise ValueError(f'Unexpected game hostname: {host}')
        rules.append(('DOMAIN' if separator and mode == 'full' else 'DOMAIN-SUFFIX', host))
    return rules


def build_games(cache, domain_pattern, matches):
    output = []
    for line in (ROOT / 'custom-games.list').read_text().splitlines():
        kind, separator, value = line.partition(',')
        if not separator or kind not in {'DOMAIN', 'DOMAIN-SUFFIX'} or '.' not in value or not domain_pattern.fullmatch(value):
            raise ValueError(f'Unexpected custom game entry: {line}')
        output.append((kind, value.lower()))
    with tempfile.TemporaryDirectory() as directory:
        for name, (minimum, example) in SOURCES.items():
            path = cache / name if cache else Path(directory) / name
            if not cache:
                subprocess.run(['curl', '--fail', '--silent', '--show-error', '--proto', '=https', '--retry', '2',
                                '--connect-timeout', '10', '--max-time', '25', '--max-filesize', '1000000',
                                '-o', str(path), f'{UPSTREAM}/{name}'], check=True)
            rules = parse_source(path.read_bytes(), domain_pattern)
            if not minimum <= len(set(rules)) <= 800 or not matches(example, rules):
                raise ValueError(f'{name}: coverage check failed ({len(rules)} entries)')
            output.extend(rules)
            print(f'Game coverage: {example} → Steam')
    output = list(dict.fromkeys(output))
    for host in ('www.cdprojektred.com', 'www.cyberpunk.net', 'www.epicgames.com', 'www.ea.com'):
        if not matches(host, output):
            raise ValueError(f'Game regression: {host}')
        print(f'Game coverage: {host} → Steam')
    if len(output) < 130 or any(matches(host, output) for host in ('steamchina.com', 'www.amazonaws.com', 'www.icloud.com', 'chatgpt.com')):
        raise ValueError('Games rules are unexpectedly small or match unrelated sites')
    return output
