"""HTTP transport for the ecoNET300 local API."""

from __future__ import annotations

import base64
import dataclasses
import json
from datetime import UTC, datetime
from typing import Any

import aiohttp

from .exceptions import EcoNetAuthError, EcoNetConnectionError, EcoNetWriteError
from .models import EditParams, RegParams, SysParams

REG_TIMEOUT = 10.0
EDIT_TIMEOUT = 30.0  # editParams takes ~5 s on the controller


def normalize_host(host: str) -> str:
    host = host.strip().rstrip("/")
    return host if host.startswith(("http://", "https://")) else f"http://{host}"


class EcoNetClient:
    """Reads and writes ecoNET300 parameters. No retries: callers decide."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        username: str,
        password: str,
        *,
        reg_timeout: float = REG_TIMEOUT,
        edit_timeout: float = EDIT_TIMEOUT,
    ) -> None:
        self._session = session
        self.reg_timeout = reg_timeout
        self.edit_timeout = edit_timeout
        self._base = normalize_host(host)
        token = base64.b64encode(f"{username}:{password}".encode()).decode()
        self._headers = {"Authorization": f"Basic {token}"}

    async def _get(self, path: str, seconds: float, params: dict[str, str] | None = None) -> dict[str, Any]:
        try:
            async with self._session.get(
                f"{self._base}/econet/{path}",
                params=params,
                headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=seconds),
            ) as resp:
                if resp.status == 401:
                    raise EcoNetAuthError("credentials rejected")
                if resp.status != 200:
                    raise EcoNetConnectionError(f"{path}: HTTP {resp.status}")
                text = await resp.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise EcoNetConnectionError(f"{path}: {type(err).__name__}") from err
        try:
            data = json.loads(text)
        except ValueError as err:
            raise EcoNetConnectionError(f"{path}: invalid JSON") from err
        if not isinstance(data, dict):
            raise EcoNetConnectionError(f"{path}: unexpected payload")
        return data

    async def fetch_reg_params(self) -> RegParams:
        data = await self._get("regParams", self.reg_timeout)
        try:
            return RegParams.from_json(data)
        except ValueError as err:
            raise EcoNetConnectionError(str(err)) from err

    async def fetch_edit_params(self) -> EditParams:
        data = await self._get("editParams", self.edit_timeout)
        try:
            return dataclasses.replace(EditParams.from_json(data), fetched_at=datetime.now(UTC))
        except ValueError as err:
            raise EcoNetConnectionError(str(err)) from err

    async def fetch_sys_params(self) -> SysParams:
        return SysParams.from_json(await self._get("sysParams", self.reg_timeout))

    async def write(self, name: str, value: int) -> dict[str, Any]:
        """Raw write; use ParameterWriter for validated writes."""
        data = await self._get("newParam", self.reg_timeout, params={"newParamName": name, "newParamValue": str(value)})
        if data.get("result") != "OK":
            raise EcoNetWriteError(f"{name}={value} rejected: {data}")
        return data
