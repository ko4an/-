import argparse
import asyncio
import json
import logging
import random
import subprocess
import time

import parser
import config_gen
import tester

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def main(test_run=False):
    tester.download_xray()

    logging.info("Fetching proxy subscriptions...")
    nodes = parser.get_parsed_nodes()

    if not nodes:
        logging.error("Failed to fetch any proxy nodes.")
        return

    logging.info(f"Fetched {len(nodes)} unique proxy nodes.")

    # Optional: shuffle and take a subset to limit testing time
    # testing all 100+ nodes takes too long for a single script run
    subset_size = 30
    if len(nodes) > subset_size:
        nodes = random.sample(nodes, subset_size)

    logging.info(f"Selected {len(nodes)} nodes for testing.")

    test_config = config_gen.generate_xray_config(nodes, test_mode=True)

    working_nodes = await tester.run_tests(nodes, test_config, timeout=5)

    if not working_nodes:
        logging.error("No working proxies found among the tested nodes.")
        return

    best_node, latency = working_nodes[0]
    logging.info(f"Best node selected: {best_node['name']} ({best_node['protocol']}) with latency {latency:.3f}s")

    final_config = config_gen.generate_xray_config([best_node], test_mode=False)

    with open('config.json', 'w') as f:
        json.dump(final_config, f, indent=2)

    logging.info("Generated final config.json.")

    if test_run:
        logging.info("Test run successful. Exiting...")
        return

    logging.info("Starting local proxy server on SOCKS5:1080, HTTP:1081")
    logging.info("Press Ctrl+C to stop.")

    try:
        subprocess.run(['./xray', 'run', '-c', 'config.json'])
    except KeyboardInterrupt:
        logging.info("Shutting down proxy server.")

if __name__ == '__main__':
    arg_parser = argparse.ArgumentParser(description="VPN proxy fetcher and tester")
    arg_parser.add_argument('--test-run', action='store_true', help="Run the test suite and exit without starting the proxy server")
    args = arg_parser.parse_args()

    asyncio.run(main(test_run=args.test_run))
