import json

def get_outbound_settings(node):
    if node['protocol'] == 'vmess':
        return {
            "vnext": [{
                "address": node['address'],
                "port": node['port'],
                "users": [{
                    "id": node['uuid'],
                    "alterId": node['alter_id'],
                    "security": node['cipher']
                }]
            }]
        }
    elif node['protocol'] == 'vless':
        outbound = {
            "vnext": [{
                "address": node['address'],
                "port": node['port'],
                "users": [{
                    "id": node['uuid'],
                    "encryption": "none"
                }]
            }]
        }
        if node.get('flow'):
            outbound['vnext'][0]['users'][0]['flow'] = node['flow']
        return outbound
    elif node['protocol'] == 'trojan':
        return {
            "servers": [{
                "address": node['address'],
                "port": node['port'],
                "password": node['password']
            }]
        }
    return {}

def get_stream_settings(node):
    settings = {
        "network": node['network'],
        "security": node.get('security', 'none'),
    }

    # TLS settings
    if node.get('security') == 'tls':
        tls_settings = {
            "serverName": node.get('sni') or node.get('host') or node.get('address'),
            "rejectUnknownSni": False
        }
        if node.get('alpn'):
            tls_settings['alpn'] = node['alpn'].split(',')
        settings["tlsSettings"] = tls_settings

    # Reality settings
    if node.get('security') == 'reality':
        reality_settings = {
            "serverName": node.get('sni', ''),
            "publicKey": node.get('pbk', ''),
            "shortId": node.get('sid', ''),
            # Xray realityspiderX usually expects a specific path like "/" or is optional.
            # fp (fingerprint) goes into tlsSettings or reality fingerprint but Xray handles it differently.
            # Let's use it as fingerprint.
            "fingerprint": node.get('fp', 'chrome')
        }
        if node.get('fp', '').startswith('/'):
            reality_settings['spiderX'] = node.get('fp', '/')
        else:
             reality_settings['spiderX'] = "/"
        settings["realitySettings"] = reality_settings

    # Network settings
    if node['network'] == 'ws':
        settings['wsSettings'] = {
            "path": node.get('path', '/'),
            "headers": {
                "Host": node.get('host', '')
            }
        }
    elif node['network'] == 'grpc':
        settings['grpcSettings'] = {
            "serviceName": node.get('path', '') or node.get('host', ''),
            "multiMode": False
        }
    elif node['network'] == 'tcp':
        # Sometimes there's header obfuscation
        if node.get('headerType') == 'http':
            settings['tcpSettings'] = {
                "header": {
                    "type": "http",
                    "request": {
                        "path": [node.get('path', '/')],
                        "headers": {
                            "Host": [node.get('host', '')]
                        }
                    }
                }
            }

    return settings

def generate_xray_config(nodes, test_mode=True):
    inbounds = []
    outbounds = []
    routing_rules = []

    if test_mode:
        # Create a socks inbound and a corresponding outbound for each node
        for i, node in enumerate(nodes):
            tag = f"proxy_{i}"
            port = 10000 + i # start socks proxy at port 10000

            inbounds.append({
                "port": port,
                "listen": "127.0.0.1",
                "protocol": "socks",
                "settings": {
                    "udp": True
                },
                "tag": f"inbound_{i}"
            })

            outbounds.append({
                "protocol": node['protocol'],
                "settings": get_outbound_settings(node),
                "streamSettings": get_stream_settings(node),
                "tag": tag
            })

            routing_rules.append({
                "type": "field",
                "inboundTag": [f"inbound_{i}"],
                "outboundTag": tag
            })

    else:
        # Single mode: standard setup for local client
        node = nodes[0] if nodes else None
        if node:
            inbounds = [
                {
                    "port": 1080,
                    "listen": "127.0.0.1",
                    "protocol": "socks",
                    "settings": {
                        "udp": True
                    }
                },
                {
                    "port": 1081,
                    "listen": "127.0.0.1",
                    "protocol": "http"
                }
            ]

            outbounds.append({
                "protocol": node['protocol'],
                "settings": get_outbound_settings(node),
                "streamSettings": get_stream_settings(node),
                "tag": "proxy"
            })

    outbounds.append({
        "protocol": "freedom",
        "tag": "direct"
    })

    config = {
        "log": {
            "loglevel": "warning"
        },
        "inbounds": inbounds,
        "outbounds": outbounds,
        "routing": {
            "domainStrategy": "AsIs",
            "rules": routing_rules
        }
    }

    return config
