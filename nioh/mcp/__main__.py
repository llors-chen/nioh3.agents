"""Run the MCP server: default stdio, or --http for local Streamable HTTP."""

import argparse
import json
from pathlib import Path

from ..models.deepseek import DeepSeek
from .server import create_server
from .service import KnowledgeService


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m nioh.mcp",
        description="仁王3本地知识/配装/图片 MCP 服务（只读，默认本地优先）",
    )
    parser.add_argument(
        "--http",
        action="store_true",
        help="启用 Streamable HTTP（仅 127.0.0.1），默认使用 stdio",
    )
    parser.add_argument("--port", type=int, default=8740, help="HTTP 端口，默认 8740")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="不加载 DeepSeek 配置；ask_nioh/recommend_build 仅用本机规则与证据",
    )
    parser.add_argument(
        "--data",
        default="",
        help="可选知识快照路径（默认 data/knowledge.json）；用于测试或自定义快照",
    )
    args = parser.parse_args(argv)
    if args.http and not 1 <= args.port <= 65535:
        parser.error("port 需为 1–65535")
    data = None
    if args.data:
        try:
            data = json.loads(Path(args.data).read_text(encoding="utf8"))
        except (OSError, ValueError) as err:
            parser.error(f"无法读取知识快照：{err}")
    service = KnowledgeService(data=data, remote=DeepSeek() if args.offline else None)
    server = create_server(service, host="127.0.0.1", port=args.port)
    server.run(transport="streamable-http" if args.http else "stdio")


if __name__ == "__main__":
    main()
