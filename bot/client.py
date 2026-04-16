"""Small Binance USD-M Futures REST wrapper."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
import logging
from time import time
from typing import Any
from urllib.parse import urlencode

import requests

from .exceptions import BinanceAPIError, NetworkError


@dataclass(slots=True)
class CallLog:
    verb: str
    route: str
    fields: dict[str, Any]


class FuturesRestClient:
    """Light wrapper around the Binance Futures REST API."""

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
        self.clock_skew_ms = 0

        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def submit_order(self, fields: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/fapi/v1/order", fields=fields, signed=True)

    def dry_check_order(self, fields: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/fapi/v1/order/test", fields=fields, signed=True)

    def fetch_order(self, symbol: str, order_id: int) -> dict[str, Any]:
        return self._request(
            "GET",
            "/fapi/v1/order",
            fields={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def fetch_exchange_info(self) -> dict[str, Any]:
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def fetch_price(self, symbol: str) -> dict[str, Any]:
        return self._request("GET", "/fapi/v1/ticker/price", fields={"symbol": symbol})

    def fetch_server_time(self) -> dict[str, Any]:
        return self._request("GET", "/fapi/v1/time")

    def _request(
        self,
        verb: str,
        route: str,
        *,
        fields: dict[str, Any] | None = None,
        signed: bool = False,
        retried: bool = False,
    ) -> dict[str, Any]:
        outgoing = dict(fields or {})

        if signed:
            outgoing["timestamp"] = int(time() * 1000) + self.clock_skew_ms
            outgoing["recvWindow"] = self.recv_window
            outgoing["signature"] = self._sign(outgoing)

        call = CallLog(verb=verb.upper(), route=route, fields=outgoing)
        self._log_request(call)

        url = f"{self.base_url}{route}"
        try:
            reply = self.session.request(
                method=call.verb,
                url=url,
                params=outgoing if call.verb == "GET" else None,
                data=outgoing if call.verb != "GET" else None,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            self.logger.exception("Request to Binance failed before a response was received.")
            raise NetworkError(f"Network error while calling Binance: {exc}") from exc

        self._log_response(call, reply)
        body = self._read_json(reply)

        if reply.ok:
            return body

        if signed and not retried and body.get("code") == -1021:
            self._sync_clock()
            return self._request(verb, route, fields=fields, signed=signed, retried=True)

        raise BinanceAPIError(
            body.get("msg", "Binance API request failed."),
            status_code=reply.status_code,
            code=body.get("code"),
        )

    def _read_json(self, reply: requests.Response) -> dict[str, Any]:
        try:
            data = reply.json()
        except json.JSONDecodeError as exc:
            raise BinanceAPIError(
                f"Binance returned a non-JSON response: {reply.text}",
                status_code=reply.status_code,
            ) from exc

        if isinstance(data, dict):
            return data
        return {"data": data}

    def _sign(self, fields: dict[str, Any]) -> str:
        message = urlencode(fields, doseq=True)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _sync_clock(self) -> None:
        response = self.session.get(f"{self.base_url}/fapi/v1/time", timeout=self.timeout)
        response.raise_for_status()
        server_time = int(response.json()["serverTime"])
        self.clock_skew_ms = server_time - int(time() * 1000)
        self.logger.info("clock_sync skew_ms=%s", self.clock_skew_ms)

    def _log_request(self, call: CallLog) -> None:
        safe_fields = {name: value for name, value in call.fields.items() if name != "signature"}
        self.logger.info(
            "binance_request verb=%s route=%s fields=%s",
            call.verb,
            call.route,
            json.dumps(safe_fields, sort_keys=True, default=str),
        )

    def _log_response(self, call: CallLog, reply: requests.Response) -> None:
        text = reply.text
        if len(text) > 1000:
            text = f"{text[:1000]}...<truncated>"
        self.logger.info(
            "binance_response verb=%s route=%s status=%s body=%s",
            call.verb,
            call.route,
            reply.status_code,
            text,
        )
