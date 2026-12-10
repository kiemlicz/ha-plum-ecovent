"""Stateful fake ecoNET300 HTTP server built from fixtures."""

from __future__ import annotations

import asyncio
import base64
import copy
import json
from pathlib import Path
from typing import Any

from aiohttp import web
from aiohttp.test_utils import TestServer

FIXTURES = Path(__file__).parent / "fixtures"
USERNAME = "user"
PASSWORD = "secret"


def load_fixture(unit: str, name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / unit / f"{name}.json").read_text())
    return data


class FakeEcoNet:
    """Serves regParams/editParams/sysParams and applies newParam writes."""

    def __init__(self, unit: str = "onyx") -> None:
        self.reg = load_fixture(unit, "regParams")
        self.edit = load_fixture(unit, "editParams")
        self.sys = load_fixture(unit, "sysParams")
        self.requests: list[tuple[str, dict[str, str]]] = []
        self.writes: list[tuple[str, str]] = []
        self.offline = False
        self.delay: dict[str, float] = {}  # path -> seconds before answering
        self.status: int | None = None
        self.write_result = "OK"
        self.ignore_writes = False
        self.server: TestServer | None = None

    # state helpers
    def _index(self, name: str) -> str | None:
        for index, item in self.edit["data"].items():
            if item.get("name") == name:
                return str(index)
        return None

    def get(self, name: str) -> Any:
        index = self._index(name)
        return self.edit["data"][index]["value"] if index else self.reg["curr"].get(name)

    def set(self, name: str, value: Any) -> None:
        index = self._index(name)
        if index:
            self.edit["data"][index]["value"] = value
        if name in self.reg["curr"]:
            self.reg["curr"][name] = value

    def set_info(self, info_id: int, value: Any, visible: bool | None = True) -> None:
        item = self.edit["informationParams"][str(info_id)]
        item[0] = visible
        item[1][0][0] = value

    def count(self, path: str) -> int:
        return sum(1 for p, _ in self.requests if p == path)

    @property
    def host(self) -> str:
        assert self.server is not None
        return f"127.0.0.1:{self.server.port}"

    # HTTP
    async def handle(self, request: web.Request) -> web.Response:
        path = request.match_info["path"]
        self.requests.append((path, dict(request.query)))
        if path in self.delay:
            await asyncio.sleep(self.delay[path])
        if self.offline:
            raise web.HTTPServiceUnavailable
        if self.status is not None:
            return web.Response(status=self.status)
        expected = "Basic " + base64.b64encode(f"{USERNAME}:{PASSWORD}".encode()).decode()
        if request.headers.get("Authorization") != expected:
            return web.Response(status=401)
        if path == "regParams":
            return web.json_response(self.reg)
        if path == "editParams":
            return web.json_response(self.edit)
        if path == "sysParams":
            return web.json_response(self.sys)
        if path == "newParam":
            name = request.query["newParamName"]
            value = request.query["newParamValue"]
            self.writes.append((name, value))
            if self.write_result == "OK" and not self.ignore_writes:
                self.set(name, int(value))
            # the module answers with text/html
            body = json.dumps({"paramName": name, "paramValue": int(value), "result": self.write_result})
            return web.Response(text=body, content_type="text/html")
        return web.json_response({"error": "not implemented"})

    # manual control, used by dev/: change what the "controller" reports
    async def handle_control(self, request: web.Request) -> web.Response:
        query = request.query
        if "name" in query:
            self.set(query["name"], json.loads(query["value"]))
        elif "info" in query:
            self.set_info(int(query["info"]), json.loads(query["value"]))
        return web.json_response(
            {"curr": self.reg["curr"], "data": {i["name"]: i["value"] for i in self.edit["data"].values()}}
        )

    def app(self) -> web.Application:
        app = web.Application()
        app.router.add_get("/econet/{path}", self.handle)
        app.router.add_get("/fake", self.handle_control)
        return app

    async def start(self) -> None:
        app = self.app()
        self.server = TestServer(app, host="127.0.0.1")
        await self.server.start_server()

    async def stop(self) -> None:
        if self.server:
            await self.server.close()

    def snapshot(self) -> dict[str, Any]:
        return copy.deepcopy({"reg": self.reg, "edit": self.edit, "sys": self.sys})


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Fake ecoNET300 module serving the scrubbed fixtures")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--unit", default="onyx")
    args = parser.parse_args()
    web.run_app(FakeEcoNet(args.unit).app(), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
