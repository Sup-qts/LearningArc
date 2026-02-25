"""
JuicySMS API Client
Full wrapper for https://juicysms.com/api
"""

import re
import time
import requests
from typing import Optional


class JuicySMSError(Exception):
    """Base exception for JuicySMS API errors."""
    pass


class NoPhoneAvailable(JuicySMSError):
    pass


class OrderAlreadyOpen(JuicySMSError):
    def __init__(self, order_id: str):
        self.order_id = order_id
        super().__init__(f"Order already open: {order_id}")


class NoBalance(JuicySMSError):
    pass


class OrderExpired(JuicySMSError):
    pass


class JuicySMSClient:
    """
    Python client for the JuicySMS API.

    Usage:
        client = JuicySMSClient(api_key="YOUR_API_KEY")

        # Check balance
        balance = client.get_balance()

        # Order a number for WhatsApp (USA)
        order = client.make_order(service_id=1, country="USA")

        # Wait for the OTP
        sms = client.wait_for_sms(order["order_id"], timeout=120)
    """

    BASE_URL = "https://juicysms.com"

    def __init__(self, api_key: str):
        if not api_key or api_key == "your_api_key_here":
            raise JuicySMSError("Please provide a valid API key.")
        self.api_key = api_key
        self.session = requests.Session()

    # ──────────────────────────────────────────────
    #  Regular Verification Endpoints
    # ──────────────────────────────────────────────

    def get_balance(self) -> float:
        """Get current account balance in USD."""
        resp = self._get("/api/getbalance")
        try:
            return float(resp)
        except ValueError:
            raise JuicySMSError(f"Unexpected balance response: {resp}")

    def make_order(self, service_id: int, country: str = "NL") -> dict:
        """
        Order a phone number for a specific service.

        Args:
            service_id: The service ID (find IDs on your JuicySMS dashboard).
            country:    Country code — USA, NL, UK, etc.

        Returns:
            dict with keys: order_id, phone_number
        """
        resp = self._get("/api/makeorder", {
            "serviceId": service_id,
            "country": country.upper(),
        })

        if resp == "NO_PHONE_AVAILABLE":
            raise NoPhoneAvailable("No phone available for this service/country.")
        if resp == "NO_BALANCE":
            raise NoBalance("Insufficient balance.")
        if resp.startswith("ORDER_ALREADY_OPEN_"):
            order_id = resp.replace("ORDER_ALREADY_OPEN_", "")
            raise OrderAlreadyOpen(order_id)

        # Success: ORDER_ID_{ID}_NUMBER_{PHONE}
        match = re.match(r"ORDER_ID_(\d+)_NUMBER_(.+)", resp)
        if match:
            return {
                "order_id": match.group(1),
                "phone_number": match.group(2),
            }
        raise JuicySMSError(f"Unexpected response: {resp}")

    def get_sms(self, order_id: str) -> Optional[str]:
        """
        Check if an SMS has arrived for the given order.

        Returns:
            The SMS content string if received, None if still waiting.

        Raises:
            OrderExpired: If the order has expired/been canceled.
        """
        resp = self._get("/api/getsms", {"orderId": order_id})

        if resp == "ORDER_EXPIRED":
            raise OrderExpired("Order has expired or been canceled.")
        if resp == "WAITING":
            return None
        if resp.startswith("SUCCESS_"):
            return resp.replace("SUCCESS_", "", 1)

        raise JuicySMSError(f"Unexpected response: {resp}")

    def wait_for_sms(self, order_id: str, timeout: int = 120, interval: int = 5,
                     on_poll=None) -> str:
        """
        Poll for SMS until it arrives or timeout is reached.

        Args:
            order_id: The order ID to poll.
            timeout:  Max seconds to wait (default 120).
            interval: Seconds between polls (default 5).
            on_poll:  Optional callback(elapsed_seconds) called each poll.

        Returns:
            The SMS content string.
        """
        start = time.time()
        while True:
            elapsed = time.time() - start
            if elapsed >= timeout:
                raise JuicySMSError(f"Timed out after {timeout}s waiting for SMS.")

            sms = self.get_sms(order_id)
            if sms is not None:
                return sms

            if on_poll:
                on_poll(int(elapsed))

            time.sleep(interval)

    def cancel_order(self, order_id: str) -> bool:
        """Cancel an active order. Returns True on success."""
        resp = self._get("/api/cancelorder", {"orderId": order_id})

        if resp == "ORDER_CANCELED":
            return True
        if resp == "ORDER_ALREADY_EXPIRED":
            raise OrderExpired("Order already expired.")
        if resp == "ORDER_ALREADY_COMPLETED":
            raise JuicySMSError("Order already completed.")

        raise JuicySMSError(f"Unexpected response: {resp}")

    def skip_number(self, order_id: str) -> bool:
        """
        Skip the number on an active order (blacklists it for future orders).
        The order is canceled and you can make a new one.
        """
        resp = self._get("/api/skipnumber", {"orderId": order_id})

        if resp == "NUMBER_SKIPPED_ORDER_CANCELED":
            return True
        if resp == "ORDER_ALREADY_EXPIRED":
            raise OrderExpired("Order already expired.")
        if resp == "ORDER_ALREADY_COMPLETED":
            raise JuicySMSError("Order already completed.")

        raise JuicySMSError(f"Unexpected response: {resp}")

    def reuse_number(self, order_id: str) -> dict:
        """
        Reuse the same number from a previously completed order.
        Only available for a short time after the initial order.

        Returns:
            dict with keys: order_id, phone_number
        """
        resp = self._get("/api/reuse", {"orderId": order_id})

        if resp == "NUMBER_OFFLINE":
            raise JuicySMSError("Number is offline / no longer available.")
        if resp == "NO_BALANCE":
            raise NoBalance("Insufficient balance.")
        if resp.startswith("ORDER_ALREADY_OPEN_"):
            order_id = resp.replace("ORDER_ALREADY_OPEN_", "")
            raise OrderAlreadyOpen(order_id)

        match = re.match(r"ORDER_ID_(\d+)_NUMBER_(.+)", resp)
        if match:
            return {
                "order_id": match.group(1),
                "phone_number": match.group(2),
            }
        raise JuicySMSError(f"Unexpected response: {resp}")

    # ──────────────────────────────────────────────
    #  Long-Term Rental Endpoints
    # ──────────────────────────────────────────────

    def new_rental(self, country: str = "NL") -> dict:
        """
        Purchase a new long-term rental number.

        Args:
            country: NL or UK

        Returns:
            dict with: success, contract_id, phone_number, country
        """
        data = self._post("/api/rental/new", {"country": country.upper()})
        return data

    def extend_rental(self, contract_id: int) -> dict:
        """Extend a rental by one month."""
        return self._post("/api/rental/extend", {"contract_id": contract_id})

    def edit_rental(self, contract_id: int, auto_renew: bool) -> dict:
        """Enable or disable auto-renew on a rental."""
        return self._post("/api/rental/edit", {
            "contract_id": contract_id,
            "auto_renew": str(auto_renew).lower(),
        })

    def view_rental(self, contract_id: int) -> dict:
        """View rental info and all received SMS."""
        return self._post("/api/rental/view", {"contract_id": contract_id})

    # ──────────────────────────────────────────────
    #  Internal HTTP helpers
    # ──────────────────────────────────────────────

    def _get(self, path: str, params: dict = None) -> str:
        """Make a GET request, return response text."""
        params = params or {}
        params["key"] = self.api_key
        url = f"{self.BASE_URL}{path}"
        r = self.session.get(url, params=params, timeout=30)
        return r.text.strip()

    def _post(self, path: str, data: dict = None) -> dict:
        """Make a POST request, return parsed JSON."""
        data = data or {}
        data["key"] = self.api_key
        url = f"{self.BASE_URL}{path}"
        r = self.session.post(url, data=data, timeout=30)

        # Rental endpoints return JSON
        try:
            result = r.json()
        except Exception:
            text = r.text.strip()
            if text == "NO_STOCK":
                raise NoPhoneAvailable("No rental numbers available for this country.")
            if text == "NO_BALANCE":
                raise NoBalance("Insufficient balance.")
            if text == "NUMBER_EXPIRED":
                raise OrderExpired("Rental contract has expired.")
            raise JuicySMSError(f"Unexpected response: {text}")

        if isinstance(result, dict) and not result.get("success", True):
            raise JuicySMSError(f"API error: {result}")

        return result

