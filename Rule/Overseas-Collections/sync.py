import argparse
import hashlib
import os
import re
import subprocess
import tempfile
from pathlib import Path

from games import build_games
from services import ai_sources, download_rules, entries, light_ads, paypal_rules, report, routing_order, service_rules, spotify_rules


ROOT = Path(__file__).resolve().parent
BASE = 'https://ruleset.skk.moe/List/non_ip'
SOURCES = {
    'stream': ('Stream Services: All', 230, ('youtube.com', 'disneyplus.com', 'twitch.tv', 'tiktok.com', 'spotify.com', 'netflix.com')),
    'global': ('General Global Services', 950, ('x.com', 'reddit.com', 'instagram.com', 'facebook.com', 'discord.com', 'github.com')),
    'ai': ('AIGC Domains', 40, ('chatgpt.com', 'claude.ai', 'gemini.google.com', 'perplexity.ai', 'grok.com')),
    'domestic': ('Domestic Domains', 500, ('baidu.com', 'taobao.com', 'qq.com', 'jd.com', 'bilibili.com')),
    'direct': ('Direct Rules', 120, ('lan', 'local', 'router')),
}
DOMAIN = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*', re.I | re.ASCII)
KEYWORD = re.compile(r'[a-z0-9._-]+', re.I | re.ASCII)
OTHER = re.compile(r'[^,\x00-\x1f\x7f]{1,400}')


def matches(host, rules):
    return any((kind == 'DOMAIN' and host == value)
               or (kind == 'DOMAIN-SUFFIX' and (host == value or host.endswith('.' + value)))
               or (kind == 'DOMAIN-KEYWORD' and value in host) for kind, value in rules)


def verify_routing(order):
    cases = {
        'pay.apple.com': 'Apple/DIRECT',
        'openapi.alipay.com': 'DIRECT',
        'pay.weixin.qq.com': 'DIRECT',
        'www.tenpay.com': 'DIRECT',
        'www.unionpay.com': 'DIRECT',
        'www.95516.com': 'DIRECT',
        'www.ccb.com': 'DIRECT',
        'www.abcchina.com': 'DIRECT',
        'www.paypalobjects.com': 'PayPal',
        'api-m.paypal.com': 'PayPal',
        'paypal.example.invalid': 'NEXT',
        'payments.google.com': 'Google',
        'pay.google.com': 'Google',
        'checkout.stripe.com': 'FINAL',
        'js.stripe.com': 'FINAL',
        'www.google.com': 'Google',
        'oauth2.googleapis.com': 'Google',
        'storage.googleapis.com': 'Google',
        'mail.google.com': 'Google',
        'drive.google.com': 'Google',
        'docs.google.com': 'Google',
        'one.google.com': 'Google',
        'www.gstatic.com': 'Google',
        'humb.apple.com': 'Apple/DIRECT',
        'www.youtube.com': 'Google',
        'music.youtube.com': 'Google',
        'm.youtube.com': 'Google',
        'youtu.be': 'Google',
        'yt.be': 'Google',
        'www.youtube-nocookie.com': 'Google',
        'youtubei.googleapis.com': 'Google',
        'youtube.googleapis.com': 'Google',
        'youtubeembeddedplayer.googleapis.com': 'Google',
        'i.ytimg.com': 'Google',
        'yt3.ggpht.com': 'Google',
        'yt3.googleusercontent.com': 'Google',
        'rr1.googlevideo.com': 'Google',
        'youtube.co.jp': 'Google',
        'www.youtubekids.com': 'Google',
        'www.bing.net': 'Microsoft',
        'www.msn.cn': 'Microsoft',
        'fast.com': 'SpeedTest',
        'github.media': 'Github/日本',
        'api.githubcopilot.com': 'OpenAI/日本',
        'pikpak.me': 'Pikpak',
        'mypikpak.com': 'Pikpak',
        '1passwordservices.com': '1Password',
        'files.1passwordusercontent.com': '1Password',
        'www.netflix.ca': 'Netflix',
        'api.nflxsearch.net': 'Netflix',
        'spotify.link': 'Spotify',
        'spotify.design': 'Spotify',
        'spotify-com.akamaized.net': 'Spotify',
        'audio-ak-spotify-com.akamaized.net': 'Spotify',
        'www.twitch.tv': '国际媒体',
        'www.xbox.com': 'Steam',
        'generativelanguage.googleapis.com': 'OpenAI/日本',
        'netflix.com.edgesuite.net': 'Netflix',
        'www.netflix.com': 'Netflix',
        'open.spotify.com': 'Spotify',
        'accounts.google.com': 'Google',
        'login.microsoftonline.com': 'Microsoft',
        'my.1password.com': '1Password',
        'duckduckgo.com': 'Gobal',
        'www.bilibili.com': 'DIRECT',
        't.me': 'Telegram',
        'www.paypal.com': 'PayPal',
        'raw.githubusercontent.com': 'Github/日本',
        '38-courier.push.apple.com': 'Apple/DIRECT',
        'appldnld.apple.com.edgesuite.net': 'Apple/DIRECT',
        'applemusic.com': 'Apple/DIRECT',
        'cdn.apple-livephotoskit.com': 'Apple/DIRECT',
        'app-site-association.networking.apple': 'Apple/DIRECT',
        'token.safebrowsing.apple': 'Apple/DIRECT',
        'edge.steam-dns.top.comcast.net': 'DIRECT',
        'dl.steam.clngaa.com': 'DIRECT',
        'client-update.queniuqe.com': 'DIRECT',
        'st.dl.bscstorage.net': 'DIRECT',
        'st.dl.eccdnx.com': 'DIRECT',
        'st.dl.pinyuncloud.com': 'DIRECT',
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
        'gs2.ww.prod.dl.playstation.net': 'Steam',
        'a.cdn.nintendo.net': 'Steam',
        'atum.hac.lp1.d4c.nintendo.net': 'Steam',
        'atum.hac.p01.d4c.nintendo.net': 'Steam',
        'bugyo.hac.lp1.eshop.nintendo.net': 'Steam',
        'ccs.wup.eshop.nintendo.net': 'Steam',
        'dist.blizzard.com': 'Steam',
        'gog-cdn-fastly.gog.com': 'Steam',
        'gamedownloads-rockstargames-com.akamaized.net': 'Steam',
        'connect.ubisoft.com': 'Steam',
        'www.battle.net': 'Steam',
        'www.gog.com': 'Steam',
        'socialclub.rockstargames.com': 'Steam',
        'www.cdprojektred.com': 'Steam',
        'www.microsoft.com': 'Microsoft',
        'chat.deepseek.com': 'NEXT',
        'routing-regression.invalid': 'NEXT',
    }
    ai_hosts = '''
        desktop.chat.openai.com ios.chat.openai.com auth.openai.com ws.chatgpt.com chatgpt.com api.openai.com
        platform.openai.com developers.openai.com cdn.oaistatic.com files.oaiusercontent.com oaistatsig.com
        cdn.openaimerge.com chatgpt.livekit.cloud openaiassets.blob.core.windows.net openaiapi-site.azureedge.net
        antigravity.google antigravity.google.com www.antigravity.google antigravity-pa.googleapis.com
        antigravity.googleapis.com antigravity.static.usercontent.goog antigravity-unleash.goog
        antigravity-hub-auto-updater-974169037036.us-central1.run.app
        antigravity-cli-auto-updater-974169037036.us-central1.run.app
        cloudcode-pa.googleapis.com daily-cloudcode-pa.googleapis.com daily-cloudcode-pa.sandbox.googleapis.com
        cloudaicompanion.googleapis.com businessaicode.googleapis.com aiplatform.googleapis.com
        gemini.google.com gemini.gstatic.com geminiweb-pa.clients6.google.com geminiweb-pa.clients.google.com
        appsgenaiserver-pa.googleapis.com appsgenaiserver-pa.clients6.google.com aistudio.google.com ai.google.dev
        alkalimakersuite-pa.clients6.google.com webchannel-alkalimakersuite-pa.clients6.google.com
        notebooklm.google.com notebooklm.googleapis.com notebooklm-pa.googleapis.com labstailwind.pa.googleapis.com
        jules.google.com jules.googleapis.com flow.google labs.google aisandbox-pa.googleapis.com stitch.withgoogle.com
        opal.google colab.research.google.com api.anthropic.com claude.ai claude.app claudeusercontent.com
        api2.cursor.sh api.cursorapi.com grok.x.com copilot.cloud.microsoft chat.mistral.ai
        hatch.metaaivm.com api.muse.ai
    '''.split()
    cases.update(dict.fromkeys(ai_hosts, 'OpenAI/日本'))
    overlaps = 0
    for host, expected in cases.items():
        policies = [policy for policy, rules in order if matches(host, rules)]
        actual = policies[0] if policies else 'NEXT'
        overlaps += len(set(policies)) > 1
        if actual != expected:
            raise ValueError(f'Routing regression: {host}: expected {expected}, got {actual}')
        print(f'Routing check: {host} → {actual} (also {policies[1:]})')
    report(f'通过 {len(cases)} 项公开域名检查，其中 {overlaps} 项命中多个策略，已核对首条命中。')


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
        if kind not in {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'DOMAIN-WILDCARD', 'USER-AGENT', 'PROCESS-NAME'} or not pattern.fullmatch(value):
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
    rules = list(dict.fromkeys((kind, value) for kind, value in custom + upstream + ai_sources(DOMAIN)
                              if kind in {'DOMAIN', 'DOMAIN-SUFFIX'} and value not in {
                                  'api.github.com', '7h15.rul353t.1s.m4d3.by.sukk4w.skk.moe'}))
    protected = ('google.com', 'googleapis.com', 'gstatic.com', 'googleusercontent.com', 'google', 'goog',
                 'run.app', 'storage.googleapis.com', 'accounts.google.com', 'oauth2.googleapis.com', 'github.com',
                 'livekit.cloud', 'turn.livekit.cloud', 'host.livekit.cloud', 'cloudflare.com', 'challenges.cloudflare.com',
                 'stripe.com', 'workos.com', 'auth0.com', 'sentry.io', 'azure.com', 'azureedge.net', 'windows.net',
                 'paypal.com', 'apple.com', 'microsoft.com', 'youtube.com', 'googlevideo.com', 'api.github.com')
    if any(matches(host, rules) for host in protected) or any('.' not in host for _, host in rules):
        raise ValueError('AI list captures a shared, financial or unrelated service')
    suffixes = {host for kind, host in rules if kind == 'DOMAIN-SUFFIX'}
    rules = [(kind, host) for kind, host in rules if kind != 'DOMAIN' or host not in suffixes]
    if not 65 <= len(rules) <= 2000:
        raise ValueError(f'AI: unexpected output count ({len(rules)})')
    return rules


def split_domainset(rules):
    suffixes = {value for kind, value in rules if kind == 'DOMAIN-SUFFIX'}
    domain_lines = list(dict.fromkeys(
        f'.{value}' if kind == 'DOMAIN-SUFFIX' else value
        for kind, value in rules
        if kind == 'DOMAIN-SUFFIX' or (kind == 'DOMAIN' and value not in suffixes)
    ))
    extra_rules = [(kind, value) for kind, value in rules if kind not in {'DOMAIN', 'DOMAIN-SUFFIX'}]
    return domain_lines, extra_rules


def parse_domainset_rules(lines):
    return [('DOMAIN-SUFFIX' if line.startswith('.') else 'DOMAIN', line.lstrip('.')) for line in lines]


def sync(cache, game_cache=None):
    candidates = []
    parsed = {}
    with tempfile.TemporaryDirectory() as directory:
        for name in SOURCES:
            temp = Path(directory) / f'{name}.conf'
            if cache is None:
                subprocess.run(['curl', '--fail', '--silent', '--show-error', '--proto', '=https',
                                '--retry', '4', '--retry-delay', '5', '--retry-max-time', '60',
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
    downloads = download_rules(DOMAIN)
    google, microsoft = service_rules(DOMAIN)
    spotify = spotify_rules(DOMAIN)
    paypal = paypal_rules()
    order = routing_order(parsed['stream'], parsed['global'], ai, games, downloads, google, microsoft, spotify, paypal)
    verify_routing(order)
    outputs = {'steam-download': downloads, 'google': google, 'microsoft': microsoft, 'spotify': spotify, 'paypal': paypal}
    try:
        outputs['ads-light'] = light_ads(DOMAIN)
    except (ValueError, subprocess.SubprocessError) as error:
        if not (ROOT / 'dist/ads-light.list').exists():
            raise
        report(f'::warning::可选广告表保留上一版，上游检查未通过 {error}')
    for name, rows in outputs.items():
        header = ('# AWAvenue Only.Ads filtered exact hosts, GPL-3.0. See ../LICENSE-AWAvenue and ../services.py.\n'
                  if name == 'ads-light' else '# SukkaW/Surge and v2fly/domain-list-community. See ../README.md and ../services.py.\n')
        data = header + ''.join(f'{kind},{host}\n' for kind, host in rows)
        candidates.append((ROOT / f'dist/{name}.list', data.encode(), len(rows)))
    ai_lines = ['# Surge 海外 AI 专用域名，交给 OpenAI 策略组。',
                '# GitHub Actions 自动生成，手动修改请编辑 custom-ai.list。',
                '# v2fly/domain-list-community: data/google-deepmind and data/openai (see ../LICENSE-v2fly).',
                '# Source: https://ruleset.skk.moe/List/non_ip/ai.conf',
                '# AGPL-3.0; see ../LICENSE and ../sources/ai.conf.',
                *[f'{kind},{value}' for kind, value in ai]]
    candidates.append((ROOT / 'dist/ai.list', ('\n'.join(ai_lines) + '\n').encode(), len(ai)))
    games_data = ('\n'.join(f'{kind},{value}' for kind, value in games) + '\n').encode()
    candidates.append((ROOT / 'dist/games.list', games_data, len(games)))
    split_inputs = {
        'ai': ai,
        'games': games,
        'steam-download': downloads,
        'google': google,
        'microsoft': microsoft,
        'spotify': spotify,
        'paypal': paypal,
        'stream': parsed['stream'],
        'global': parsed['global'],
        'domestic': parsed['domestic'],
        'direct': parsed['direct'],
    }
    if 'ads-light' in outputs:
        split_inputs['ads-light'] = outputs['ads-light']
    split_parsed = {}
    for name, rows in split_inputs.items():
        d_lines, e_rules = split_domainset(rows)
        if not d_lines:
            raise ValueError(f'{name}: empty DOMAIN-SET output')
        d_header = f'# Surge DOMAIN-SET ({name}), auto-generated by GitHub Actions from dist/{name}.list.\n'
        candidates.append((ROOT / f'dist/domainset/{name}.conf', (d_header + '\n'.join(d_lines) + '\n').encode(), len(d_lines)))
        split_parsed[name] = parse_domainset_rules(d_lines) + e_rules
        if e_rules:
            e_header = f'# Surge residual non-domain RULE-SET ({name}); pair with dist/domainset/{name}.conf.\n'
            e_data = e_header + ''.join(f'{kind},{val}\n' for kind, val in e_rules)
            candidates.append((ROOT / f'dist/non_ip/{name}.conf', e_data.encode(), len(e_rules)))
    split_order = routing_order(
        split_parsed['stream'], split_parsed['global'], split_parsed['ai'], split_parsed['games'],
        split_parsed['steam-download'], split_parsed['google'], split_parsed['microsoft'],
        split_parsed['spotify'], split_parsed['paypal']
    )
    verify_routing(split_order)
    for destination, data, count in candidates:
        before = set(entries(destination.read_text())) if destination.exists() else set()
        after = set(entries(data.decode()))
        if destination.name == 'google.list':
            regional = {line for line in after if re.fullmatch(r'DOMAIN-SUFFIX,youtube(?:\.(?:co|com))?\.[a-z]{2,}', line)}
            if not 100 <= len(regional) <= 250:
                raise ValueError('Unexpected YouTube region count')
            if before and 'DOMAIN-SUFFIX,youtube.com' not in before:
                before_size = len(before | regional)
            else:
                before_size = len(before)
        else:
            before_size = len(before)
        migrating_ai = (destination.name == 'ai.list' and before and hashlib.sha256(destination.read_bytes()).hexdigest()
                        == '14b54949867ff4510f9a14c89dd7ebf341d8f66c1c9e30fbf145e32739a6a108')
        if migrating_ai:
            if not 155 <= len(after) <= 210 or any(not matches(row.split(',')[1], ai) for row in before):
                raise ValueError('AI migration lost previous coverage or has unexpected size')
        elif not after or (before and not 0.70 * before_size <= len(after) <= 1.45 * before_size):
            raise ValueError(f'{destination.name}: unexpected size change')
        rel = destination.relative_to(ROOT)
        report(f'`{rel}` 共 {count} 条，新增 {len(after - before)} 条，移除 {len(before - after)} 条。')
    for destination, data, count in candidates:
        destination.parent.mkdir(parents=True, exist_ok=True)
        updated = not destination.exists() or destination.read_bytes() != data
        if updated:
            temp = destination.with_suffix('.tmp')
            temp.write_bytes(data)
            temp.replace(destination)
        print(f'{destination.relative_to(ROOT)}: {count} rules; {"changed" if updated else "unchanged"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', type=Path, help='Use local upstream snapshots for verification')
    parser.add_argument('--game-cache', type=Path, help='Use local game source snapshots for verification')
    args = parser.parse_args()
    sync(args.cache, args.game_cache)
