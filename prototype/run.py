"""Serve the browser prototype with a locally supplied research export."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB = Path(__file__).resolve().parent / "web"


def prepare(path):
    archive = json.loads(path.read_text(encoding="utf-8-sig"))
    market = archive.pop("market")
    agents = archive["agents"]
    if len(market) != 125 or len(agents) != 15:
        raise ValueError("請使用五個年齡群、三種偏好全選的完整五日 JSON。")
    for agent in agents:
        if len(agent["rows"]) != 5:
            raise ValueError("缺少完整的五日決策。")
    for name, payload in [("market", market), ("cohorts", archive)]:
        (WEB / f"{name}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path, nargs="?")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if args.export:
        prepare(args.export)
    if not all((WEB / name).is_file() for name in ("market.json", "cohorts.json")):
        parser.error("首次啟動請提供完整研究紀錄 JSON，詳見 prototype/README.md。")
    if not args.prepare_only:
        handler = partial(SimpleHTTPRequestHandler, directory=str(WEB))
        with ThreadingHTTPServer(("127.0.0.1", 8765), handler) as server:
            print("http://127.0.0.1:8765", flush=True)
            server.serve_forever()


if __name__ == "__main__":
    main()
