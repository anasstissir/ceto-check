from __future__ import annotations

import argparse
import json
import os
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from .ai_assistant import AIExtractionAssistant
from .engine import RuleEngine
from .models import ProductQuery


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(
        self,
        *args: Any,
        engine: RuleEngine,
        assistant: AIExtractionAssistant,
        static_dir: Path,
        **kwargs: Any,
    ) -> None:
        self.engine = engine
        self.assistant = assistant
        super().__init__(*args, directory=str(static_dir), **kwargs)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(payload.decode("utf-8"))

    def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            body = self._read_json()
        except json.JSONDecodeError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid json"})
            return

        if parsed.path == "/api/evaluate":
            self._handle_evaluate(body)
            return
        if parsed.path == "/api/ai/extract":
            self._handle_ai_extract(body)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    def _handle_evaluate(self, body: Dict[str, Any]) -> None:
        try:
            query = ProductQuery(
                ingredient=str(body["ingredient"]),
                concentration_pct=float(body["concentration_pct"]),
                product_category=str(body.get("product_category", "leave_on")),
                target_population=str(body.get("target_population", "general")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            self._send_json(
                HTTPStatus.BAD_REQUEST, {"error": f"invalid evaluate request: {exc}"}
            )
            return

        result = self.engine.evaluate(query)
        self._send_json(HTTPStatus.OK, result.to_dict())

    def _handle_ai_extract(self, body: Dict[str, Any]) -> None:
        legal_text = str(body.get("legal_text", "")).strip()
        if not legal_text:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "legal_text is required"},
            )
            return

        suggestion = self.assistant.suggest_row(
            legal_text=legal_text,
            ingredient_hint=str(body.get("ingredient_hint", "")),
            annex_hint=str(body.get("annex_hint", "")),
            entry_hint=str(body.get("entry_hint", "")),
        )
        self._send_json(HTTPStatus.OK, suggestion.to_dict())


def run_server(
    *,
    host: str,
    port: int,
    rules_path: Path,
    static_dir: Path,
    ai_backend: str,
) -> None:
    engine = RuleEngine.from_json(rules_path)
    assistant = AIExtractionAssistant(backend=ai_backend)

    def factory(*args: Any, **kwargs: Any) -> AppHandler:
        return AppHandler(
            *args,
            engine=engine,
            assistant=assistant,
            static_dir=static_dir,
            **kwargs,
        )

    server = ThreadingHTTPServer((host, port), factory)
    print(f"server listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run frontend + API server for rule evaluation and AI extraction."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--rules", default="data/rules.json")
    parser.add_argument("--static-dir", default="web")
    parser.add_argument(
        "--ai-backend",
        default=os.getenv("AI_BACKEND", "heuristic"),
        choices=["heuristic", "openai"],
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    run_server(
        host=args.host,
        port=args.port,
        rules_path=(root / args.rules).resolve(),
        static_dir=(root / args.static_dir).resolve(),
        ai_backend=args.ai_backend,
    )


if __name__ == "__main__":
    main()
