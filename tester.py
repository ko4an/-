import os
import urllib.request
import zipfile
import subprocess
import asyncio
import time
import json
import logging
from aiohttp_socks import ProxyConnector
import aiohttp

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def download_xray():
    if os.path.exists('./xray'):
        logging.info("Xray already exists.")
        return

    url = "https://github.com/XTLS/Xray-core/releases/latest/download/Xray-linux-64.zip"
    zip_path = "xray.zip"

    logging.info("Downloading Xray...")
    urllib.request.urlretrieve(url, zip_path)

    logging.info("Unzipping Xray...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extract('xray', path='.')

    os.remove(zip_path)
    os.chmod('./xray', 0o755)
    logging.info("Xray downloaded and configured.")

async def test_proxy(port, node, timeout=5):
    proxy = f"socks5://127.0.0.1:{port}"
    connector = ProxyConnector.from_url(proxy)

    start_time = time.time()
    try:
        async with aiohttp.ClientSession(connector=connector) as session:
            async with session.get('http://cp.cloudflare.com/generate_204', timeout=timeout) as response:
                if response.status == 204:
                    latency = time.time() - start_time
                    logging.info(f"Node {node['name']} (Port {port}) SUCCESS - {latency:.3f}s")
                    return node, latency
    except Exception as e:
        logging.info(f"Node {node['name']} (Port {port}) FAILED: {e}")
        pass
    return None, float('inf')

async def run_tests(nodes, config, timeout=5):
    with open('test_config.json', 'w') as f:
        json.dump(config, f)

    logging.info("Starting Xray for testing...")
    # Add -format json explicitly and allow logs to stdout to see any issues
    process = subprocess.Popen(
        ['./xray', 'run', '-c', 'test_config.json'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    # Wait for Xray to start
    await asyncio.sleep(3)

    tasks = []
    for i, node in enumerate(nodes):
        port = 10000 + i
        tasks.append(test_proxy(port, node, timeout))

    logging.info(f"Testing {len(nodes)} nodes concurrently...")
    results = await asyncio.gather(*tasks)

    process.terminate()
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()

    # if os.path.exists('test_config.json'):
    #     os.remove('test_config.json')

    working_nodes = [(node, latency) for node, latency in results if node is not None]
    working_nodes.sort(key=lambda x: x[1])

    return working_nodes
