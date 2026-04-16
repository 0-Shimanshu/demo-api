"""Thin Binance USD-M Futures client."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from time import time
from typing import Any
from urllib.parse import urlencode

import requests

from .exceptions import BinanceAPIError, NetworkError


class BinanceFuturesGateway:
    """Enough REST functionality for this assignment."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        *,
        base_url: str = "https://demo-fapi.binance.com",
        timeout: int = 15,
        recv_window: int = 5000,
        logger: logging.Logger | None = None,
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.recv_window = recv_window
        self.logger = logger or logging.getLogger("trading_bot.client")
        self.time_delta_ms = 0

        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def place_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/fapi/v1/order", payload=payload, signed=True)

    def test_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", "/fapi/v1/order/test", payload=payload, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict[str, Any]:
        return self.request(
            "GET",
            "/fapi/v1/order",
            payload={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        attempt = 0
        while True:
            data = dict(payload or {})
            if signed:
                data["timestamp"] = int(time() * 1000) + self.time_delta_ms
                data["recvWindow"] = self.recv_window
                data["signature"] = self._sign(data)

            response = self._send_once(method, path, data)
            body = self._json_body(response)

            if response.ok:
                return body

            if signed and body.get("code") == -1021 and attempt == 0:
                self._refresh_time_delta()
                attempt += 1
                continue

            raise BinanceAPIError(
                body.get("msg", "Binance API request failed."),
                status_code=response.status_code,
                code=body.get("code"),
            )

    def _send_once(self, method: str, path: str, payload: dict[str, Any]) -> requests.Response:
        method = method.upper()
        url = f"{self.base_url}{path}"
        self._log_request(method, path, payload)

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=payload if method == "GET" else None,
                data=payload if method != "GET" else None,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            self.logger.exception("Binance request did not complete.")
            raise NetworkError(f"Network error while calling Binance: {exc}") from exc

        self._log_response(method, path, response)
        return response

    def _json_body(self, response: requests.Response) -> dict[str, Any]:
        try:
            data = response.json()
        except json.JSONDecodeError as exc:
            raise BinanceAPIError(
                f"Binance returned a non-JSON response: {response.text}",
                status_code=response.status_code,
            ) from exc

        if isinstance(data, dict):
            return data
        return {"data": data}

    def _sign(self, payload: dict[str, Any]) -> str:
        query = urlencode(payload, doseq=True)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _refresh_time_delta(self) -> None:
        try:
            response = self.session.get(f"{self.base_url}/fapi/v1/time", timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            self.logger.exception("Could not sync local clock with Binance.")
            raise NetworkError(f"Could not sync Binance server time: {exc}") from exc

        server_time = int(response.json()["serverTime"])
        self.time_delta_ms = server_time - int(time() * 1000)
        self.logger.info("time_sync delta_ms=%s", self.time_delta_ms)

    def _log_request(self, method: str, path: str, payload: dict[str, Any]) -> None:
        safe_payload = {key: value for key, value in payload.items() if key != "signature"}
        self.logger.info(
            "request method=%s path=%s payload=%s",
            method,
            path,
            json.dumps(safe_payload, sort_keys=True, default=str),
        )

    def _log_response(self, method: str, path: str, response: requests.Response) -> None:
        body = response.text
        if len(body) > 1000:
            body = f"{body[:1000]}...<truncated>"
        self.logger.info(
            "response method=%s path=%s status=%s body=%s",
            method,
            path,
            response.status_code,
            body,
        )
