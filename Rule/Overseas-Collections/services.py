import os
import re
import subprocess
from pathlib import Path

from games import UPSTREAM, load_downloads

ROOT = Path(__file__).resolve().parent
RAW = 'https://raw.githubusercontent.com'
SUKKA = 'https://ruleset.skk.moe/List'
RABBIT = f'{RAW}/Rabbit-Spec/Surge/Master/Rules'
ADS = f'{RAW}/TG-Twilight/AWAvenue-Ads-Rule/main/Filters/AWAvenue-Ads-Rule-Surge-RULE-SET-Only.Ads.list'
APPLE = f'{RAW}/SHHBEST/apple-rules/main/dist/apple.list'
SHARED = {'azureedge.net', 'edgesuite.net', 'akadns.net', 'cloudapp.net', 'trafficmanager.net',
          'uservoice.com', 'akamaized.net', 'akamaihd.net', 'cloudfront.net', 'amazonaws.com'}


def fetch(url):
    return subprocess.check_output(['curl', '-fsS', '--proto', '=https', '--retry', '2', '--connect-timeout', '10',
                                    '--max-time', '25', '--max-filesize', '1000000', url]).decode('utf-8')


def entries(text):
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith(('#', '//'))]


def counted(text, marker):
    rows = entries(text)
    if f'{marker}{len(rows)}' not in text.splitlines() or not rows:
        raise ValueError(f'Incomplete upstream list ({marker})')
    return rows


def host_rules(text):
    return [tuple(line.split(',')) for line in entries(text)
            if line.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,', 'DOMAIN-KEYWORD,')) and line.count(',') == 1]


def suffixes(hosts):
    return [('DOMAIN-SUFFIX', host) for host in sorted(set(hosts))]


def ai_sources(pattern):
    filters = {
        'google-deepmind': (
            r'(?:antigravity(?:-unleash)?|gemini|jules|labs|flow|opal|notebook(?:lm)?|aistudio|makersuite|bard|deepmind|generativeai)\.google(?:\.com)?|'
            r'antigravity-unleash\.goog|antigravity\.static\.usercontent\.goog|gemini\.gstatic\.com|ai\.google\.dev|ai\.studio|gemma\.ai|deepmind\.com|stitch\.withgoogle\.com|'
            r'(?:alkalicore-pa|(?:webchannel-)?alkalimakersuite-pa|geminiweb-pa|appsgenaiserver-pa|aicode)\.clients6?\.google\.com|'
            r'(?:antigravity(?:-pa)?|cloudaicompanion|(?:daily-)?cloudcode-pa|notebooklm(?:-pa)?|labstailwind\.pa|appsgenaiserver-pa|generativelanguage|geller-pa|proactivebackend-pa|robinfrontend-pa|aisandbox-pa|aicode|aida)\.googleapis\.com'),
        'openai': (r'(?:openai|chatgpt|chat|sora|searchgpt|oaistatic|oaistatsig|oaiusercontent|openaimerge)\.com|openai\.org|chatgpt\.site|'
                   r'chatgpt\.livekit\.cloud|openai\.com\.cdn\.cloudflare\.net|(?:openaiapi-site|production-openaicom-storage)\.azureedge\.net|'
                   r'openaicom\.imgix\.net|openai(?:assets|comproduction[a-z0-9]+)\.blob\.core\.windows\.net|openaicom-api-[a-z0-9-]+\.z01\.azurefd\.net'),
    }
    required = {'google-deepmind': {'gemini.google.com', 'antigravity.google', 'notebooklm.google.com'},
                'openai': {'openai.com', 'chatgpt.com', 'oaistatic.com'}}
    output = []
    for name, expression in filters.items():
        selected = []
        for row in entries(fetch(f'{UPSTREAM}/{name}')):
            fields = row.partition('#')[0].split()
            if len(fields) != 1 or fields[0].startswith(('regexp:', 'include:')):
                continue
            token = fields[0].lower()
            host = token.removeprefix('full:').removeprefix('domain:')
            if not pattern.fullmatch(host) or not re.fullmatch(expression, host):
                continue
            kind = 'DOMAIN' if token.startswith('full:') or host.endswith(('.azureedge.net', '.azurefd.net', '.windows.net', '.imgix.net')) else 'DOMAIN-SUFFIX'
            selected.append((kind, host))
        if not required[name].issubset({host for _, host in selected}) or not (12 <= len(selected) <= 120):
            raise ValueError(f'{name}: unexpected AI source coverage')
        report(f'v2fly `{name}` 通过筛选 {len(selected)} 条。')
        output.extend(selected)
    return output


def paypal_rules():
    reviewed = {'paypal.com', 'paypal.me', 'paypalobjects.com', 'paypal-dynamic.com', 'paypal-mktg.com',
                'paypal.com.cn', 'paypal.com.hk', 'paypal.com.sg', 'paypal.jp', 'paypal.hk', 'paypal.ca',
                'paypal.us', 'paypalhere.com', 'paypal-community.com', 'paypalinc.com', 'paypalcorp.com'}
    upstream = {row.split()[0] for row in entries(fetch(f'{UPSTREAM}/paypal'))}
    if not {'paypal.com', 'paypalobjects.com', 'paypal.me'}.issubset(upstream):
        raise ValueError('Incomplete PayPal source')
    return suffixes((reviewed & upstream) | {'paypal-mktg.com'})


def domains(name):
    hosts = set()
    for row in entries(fetch(f'{UPSTREAM}/{name}')):
        fields = row.split('#')[0].split()
        if fields and fields[1:] in ([], ['@cn']):
            hosts.add(fields[0].lower())
    if name + '.com' not in hosts or len(hosts) < 100:
        raise ValueError(f'Incomplete v2fly source {name}')
    return hosts


def spotify_rules(pattern):
    rules = set(suffixes(['spotifynewsroom.jp', 'spotify-com.akamaized.net']))
    for row in entries(fetch(f'{UPSTREAM}/spotify')):
        fields = row.split('#')[0].split()
        if len(fields) != 1:
            continue
        host = fields[0].removeprefix('full:')
        if not pattern.fullmatch(host) or '.' not in host or host in SHARED:
            raise ValueError(f'Invalid Spotify entry {host}')
        if 'spotify' in host or host in ('pscdn.co', 'scdn.co', 'spoti.fi'):
            rules.add(('DOMAIN' if fields[0].startswith('full:') else 'DOMAIN-SUFFIX', host))
    if len(rules) < 20 or ('DOMAIN-SUFFIX', 'spotify.com') not in rules:
        raise ValueError('Incomplete Spotify coverage')
    return sorted(rules) + [('DOMAIN-KEYWORD', '-spotify-com'), ('USER-AGENT', '*Spotify*')]


def service_rules(pattern):
    google = {host for host in domains('google') if re.fullmatch(r'google(?:\.(?:co|com))?\.[a-z]{2,}|google[a-z]+\.(?:net|org|com)|gvt\d+\.com', host)}
    google.update('1e100.net 2mdn.net app-measurement.net c.gle g.co ggpht.com goo.gl googleapis.cn googleapis.com gmail.com gstatic.cn gstatic.com xn--ngstr-lra8j.com googleusercontent.com googlevideo.com'.split())
    youtube = domains('youtube')
    google.update(host for host in youtube if re.fullmatch(
        r'youtube(?:\.(?:co|com))?\.[a-z]{2,}|youtube[a-z-]+\.com|youtubego\.(?:co\.)?(?:id|in)|youtubego\.com\.br|ggpht\.cn', host))
    google.update('youtube.com youtube-nocookie.com youtu.be yt.be ytimg.com withyoutube.com'.split())
    microsoft = {host for host in domains('microsoft') if re.fullmatch(r'microsoft[a-z0-9-]*\.[a-z]{2,}', host)}
    microsoft.update(['bing.net', 'msn.cn'])
    source = fetch(f'{SUKKA}/non_ip/microsoft.conf')
    counted(source, '# Size: ')
    if '# License: AGPL 3.0' not in source or not source.rstrip().endswith('################## EOF ##################'):
        raise ValueError('Invalid Microsoft source')
    microsoft.update(host for kind, host in host_rules(source) if kind == 'DOMAIN-SUFFIX' and host not in SHARED)
    microsoft.update('microsoft.com microsoftonline.com microsoftonline.cn 1drv.com 1drv.ms hotmail.com office.com onedrive.live.com onedrive.com outlook.com bingapis.com onenote.com onenote.net azureiotcentral.com'.split())
    for host in google | microsoft:
        if not pattern.fullmatch(host) or '.' not in host or host in SHARED:
            raise ValueError(f'Unsafe service suffix {host}')
    if len(google) < 100 or len(microsoft) < 60:
        raise ValueError('Service coverage unexpectedly small')
    agents = ['com.google.ios.youtube*', 'YouTube*', 'com.google.ios.youtubemusic*', 'YouTubeMusic*']
    return suffixes(google) + [('USER-AGENT', agent) for agent in agents], suffixes(microsoft)


def download_rules(pattern):
    reviewed = load_downloads(ROOT / 'game-downloads.list', pattern)
    source = fetch(f'{SUKKA}/domainset/download.conf')
    delivery = counted(source, '# Size: ')
    steam = {line.split()[0].removeprefix('full:') for line in entries(fetch(f'{UPSTREAM}/steam'))}
    if '.steamcontent.com' not in delivery or 'steamcontent.com' not in steam or 'client-update.queniuqe.com' not in steam:
        raise ValueError('Steam download coverage lost upstream')
    selected = set(reviewed)
    for host in delivery:
        if re.fullmatch(r'steampipe(?:-[a-z0-9-]+)?\.akamaized\.net|steam\.[a-z0-9-]+\.qtlglb\.com', host):
            selected.add(('DOMAIN', host))
    for host in steam:
        if re.fullmatch(r'(?:st\.dl|dl\.steam|client-update)\.[a-z0-9-]+\.(?:com|net|cn)', host):
            selected.add(('DOMAIN', host))
    return sorted(selected)


def light_ads(pattern):
    allowed = entries((ROOT / 'ads-allow.list').read_text())
    if any('.' not in host or not pattern.fullmatch(host) for host in allowed):
        raise ValueError('Invalid ad exemption')
    source = fetch(ADS)
    rows = counted(source, '#Total lines: ')
    if '(Only.Ads)' not in source or not 300 <= len(rows) <= 3000:
        raise ValueError('Unexpected AWAvenue source')
    result = set()
    for line in rows:
        if not line.startswith('DOMAIN,'):
            continue
        host = line.split(',', 1)[1].lower()
        if not pattern.fullmatch(host) or '.' not in host:
            raise ValueError('Invalid ad domain')
        if any(host == suffix or host.endswith('.' + suffix) for suffix in allowed):
            continue
        if re.search(r'(^|[.-])(auth|oauth|login|pay|payment|captcha|verify|push|passport|account)([.-]|$)', host):
            continue
        result.add(('DOMAIN', host))
    if not 250 <= len(result) <= 2000:
        raise ValueError('Unexpected number of exact ad hosts')
    return sorted(result)


def public_rules(url):
    rules = host_rules(fetch(url))
    if not rules:
        raise ValueError(f'No domain rules from {url}')
    return rules


def routing_order(stream, global_rules, ai, games, downloads, google, microsoft, spotify, paypal):
    speed = counted(fetch(f'{SUKKA}/domainset/speedtest.conf'), '# Size: ')
    speed_rules = [('DOMAIN-SUFFIX' if row.startswith('.') else 'DOMAIN', row.lstrip('.')) for row in speed]
    return [
        ('Apple/DIRECT', public_rules(APPLE)),
        ('DIRECT', suffixes('alipay.com alipay.cn alipayobjects.com tenpay.com pay.weixin.qq.com unionpay.com chinaunionpay.com 95516.com ccb.com abcchina.com abcchina.com.cn'.split())),
        ('PayPal', paypal),
        ('Google', [('DOMAIN', 'pay.google.com'), ('DOMAIN', 'payments.google.com')]),
        ('FINAL', suffixes(['stripe.com', 'stripe.network', 'stripecdn.com'])),
        ('1Password', host_rules((ROOT.parent / '1Password.list').read_text())),
        ('Github/日本', [('DOMAIN', 'api.github.com')]),
        ('OpenAI/日本', ai),
        ('DIRECT', downloads),
        ('Gobal', suffixes(['duckduckgo.com', 'duck.com'])),
        ('Github/日本', suffixes('github.com githubusercontent.com githubassets.com github.io github.dev github.blog github.media githubapp.com githubstatus.com ghcr.io git.io dependabot.com github.community githubpreview.dev'.split())),
        ('Steam', games),
        ('Pikpak', suffixes('mypikpak.com mypikpak.net pikpak.com pikpak.net pikpak.me pikpak.io pikpakdrive.com'.split())),
        ('SpeedTest', speed_rules),
        ('Netflix', suffixes(['netflix.ca', 'nflxsearch.net', 'netflix.com.edgesuite.net']) + public_rules(f'{RABBIT}/Netflix.list')),
        ('Spotify', spotify),
        ('Telegram', public_rules(f'{SUKKA}/non_ip/telegram.conf')),
        ('Google', google), ('Microsoft', microsoft),
        ('DIRECT', public_rules(f'{RABBIT}/ChinaMedia.list')),
        ('国际媒体', stream), ('Gobal', global_rules),
    ]


def report(message):
    print(message)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
            summary.write(message + '\n\n')
