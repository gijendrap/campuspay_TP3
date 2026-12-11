"""Payment orchestration and external notification service layer."""

import os
import requests
from campuspay.exceptions import (
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.repository import WalletRepository
from campuspay.wallet import calculate_discount


class PaymentService:
    """Service orchestrating payments, discount application, and third-party notifications."""

    DEFAULT_NOTIFICATION_URL = "https://api.campuspay-notifications.internal/v1/notify"
    REQUEST_TIMEOUT_SECONDS = 5.0

    def __init__(self, repo: WalletRepository, notification_url: str = DEFAULT_NOTIFICATION_URL) -> None:
        self.repo = repo
        self.notification_url = notification_url

    def send_payment_notification(self, student_id: str, amount_cents: int, message: str) -> bool:
        """Sends an outbound notification via external HTTP API.

        Raises:
            MissingApiKeyError: If CAMPUSPAY_API_KEY is missing or empty.
            NotificationFailedError: On network error or non-200 response.

        Returns:
            True on success.
        """
        # 1. API key from environment (None or "" -> missing)
        api_key = os.getenv("CAMPUSPAY_API_KEY")
        if not api_key:
            raise MissingApiKeyError("CAMPUSPAY_API_KEY not configured")

        # 2. Outbound HTTP call — always via `requests.post` so tests can monkeypatch it
        try:
            response = requests.post(
                self.notification_url,
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "student_id": student_id,
                    "amount_cents": amount_cents,
                    "message": message,
                },
                timeout=self.REQUEST_TIMEOUT_SECONDS,
            )
        except requests.exceptions.RequestException as err:
            # 3. Network problems (ConnectionError, Timeout, ...) -> domain error.
            #    Keep the original error text so callers (and tests) can see the cause.
            raise NotificationFailedError(
                f"Failed to reach notification gateway: {err}"
            ) from err

        # 4. Server answered, but not with success
        if response.status_code != 200:
            raise NotificationFailedError(f"HTTP error: {response.status_code}")

        # 5. Success
        return True

    def pay_with_discount(self, student_id: str, amount_cents: int, item_name: str) -> int:
        """Applies student discount, deducts balance, and triggers notification.

        Returns:
            The final price in cents actually charged to the wallet.

        Raises:
            AccountNotFoundError: If the student is not registered.
            InsufficientFundsError: If wallet balance is less than final charged price.
        """
        wallet = self.repo.get_wallet(student_id)

        discount = calculate_discount(amount_cents, wallet.profile)
        final_price = amount_cents - discount

        # Check BEFORE touching the balance (no partial payment)
        if wallet.balance_cents < final_price:
            raise InsufficientFundsError(
                f"'{student_id}' has {wallet.balance_cents} cents, "
                f"needs {final_price} cents for {item_name}"
            )

        wallet.balance_cents -= final_price

        self.send_payment_notification(
            student_id, final_price, f"Payment of {final_price} cents for {item_name}"
        )

        return final_price