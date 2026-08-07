import base64
import json
import urllib.parse
import urllib.request
import re

SOURCES = [
    "https://raw.githubusercontent.com/Pawdroid/Free-servers/main/sub",
    "https://raw.githubusercontent.com/mfuu/v2ray/master/v2ray",
    "https://raw.githubusercontent.com/ermaozi/get_subscribe/main/subscribe/v2ray.txt"
]

def fetch_subscriptions(urls=SOURCES):
    configs = []
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                content = response.read().decode('utf-8').strip()
                # Attempt to decode base64 if it's base64, sometimes it's just raw links
                try:
                    # add padding if needed
                    padding = 4 - (len(content) % 4)
                    if padding != 4:
                        content += "=" * padding
                    decoded = base64.b64decode(content).decode('utf-8')
                    lines = decoded.splitlines()
                except Exception:
                    lines = content.splitlines()
                configs.extend([line.strip() for line in lines if line.strip()])
        except Exception as e:
            print(f"Failed to fetch {url}: {e}")
    return configs

def parse_vmess(link):
    try:
        base64_str = link[8:]
        padding = 4 - (len(base64_str) % 4)
        if padding != 4:
            base64_str += "=" * padding
        config_json = base64.b64decode(base64_str).decode('utf-8')
        config = json.loads(config_json)
        return {
            'protocol': 'vmess',
            'name': config.get('ps', ''),
            'address': config.get('add', ''),
            'port': int(config.get('port', 443)),
            'uuid': config.get('id', ''),
            'alter_id': int(config.get('aid', 0)),
            'cipher': config.get('scy', 'auto'),
            'network': config.get('net', 'tcp'),
            'type': config.get('type', 'none'),
            'host': config.get('host', ''),
            'path': config.get('path', ''),
            'tls': config.get('tls', ''),
            'sni': config.get('sni', ''),
            'alpn': config.get('alpn', ''),
            'raw': link
        }
    except Exception as e:
        return None

def parse_vless_or_trojan(link):
    try:
        parsed_url = urllib.parse.urlparse(link)
        protocol = parsed_url.scheme
        if protocol not in ['vless', 'trojan']:
            return None

        user_info = parsed_url.username or ""
        host = parsed_url.hostname or ""
        port = parsed_url.port or 443

        query_params = urllib.parse.parse_qs(parsed_url.query)
        params = {k: v[0] for k, v in query_params.items()}

        name = urllib.parse.unquote(parsed_url.fragment)

        node = {
            'protocol': protocol,
            'name': name,
            'address': host,
            'port': int(port),
            'uuid': user_info if protocol == 'vless' else '',
            'password': user_info if protocol == 'trojan' else '',
            'network': params.get('type', 'tcp'),
            'security': params.get('security', 'none'),
            'sni': params.get('sni', ''),
            'alpn': params.get('alpn', ''),
            'pbk': params.get('pbk', ''),
            'sid': params.get('sid', ''),
            'fp': params.get('fp', ''),
            'path': params.get('path', ''),
            'host': params.get('host', ''),
            'headerType': params.get('headerType', 'none'),
            'flow': params.get('flow', ''),
            'raw': link
        }
        return node
    except Exception as e:
        return None


def parse_link(link):
    if link.startswith('vmess://'):
        return parse_vmess(link)
    elif link.startswith('vless://') or link.startswith('trojan://'):
        return parse_vless_or_trojan(link)
    return None

def get_parsed_nodes(urls=SOURCES):
    links = fetch_subscriptions(urls)
    nodes = []
    for link in set(links):  # Unique links
        node = parse_link(link)
        if node:
            nodes.append(node)
    return nodes
