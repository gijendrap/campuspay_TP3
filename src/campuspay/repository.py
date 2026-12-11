"""In-memory wallet repository with atomic transfer operations."""

from typing import Dict
from campuspay.exceptions import (
    AccountNotFoundError,
    DuplicateAccountError,
    InsufficientFundsError,
)
from campuspay.wallet import Wallet


class WalletRepository:
    """In-memory repository managing student wallet persistence and atomic transactions."""

    def __init__(self) -> None:
        self._wallets: Dict[str, Wallet] = {}

    def add_wallet(self, wallet: Wallet) -> None:
        """Stores a new wallet.

        Raises:
            DuplicateAccountError: If student_id already exists.
        """
        if wallet.student_id in self._wallets:
            raise DuplicateAccountError(
                f"Account '{wallet.student_id}' already exists"
            )
        self._wallets[wallet.student_id] = wallet

    def get_wallet(self, student_id: str) -> Wallet:
        """Retrieves a wallet by student_id.

        Raises:
            AccountNotFoundError: If student_id is not registered.
        """
        if student_id not in self._wallets:
            raise AccountNotFoundError(f"Account '{student_id}' not found")
        return self._wallets[student_id]

    def clear(self) -> None:
        """Removes all wallets (useful for test teardown)."""
        self._wallets.clear()

    def count(self) -> int:
        """Returns the total number of registered accounts."""
        return len(self._wallets)

    def transfer(self, from_id: str, to_id: str, amount_cents: int) -> None:
        """Transfers amount_cents from from_id to to_id atomically.

        ATOMICITY: every check runs BEFORE any balance is modified,
        so a failing transfer leaves both accounts untouched.
        """
        # 1. Validate the amount
        if amount_cents <= 0:
            raise ValueError("Transfer amount must be positive")

        # 2. Forbid self-transfer
        if from_id == to_id:
            raise ValueError("Cannot transfer to the same account")

        # 3. Both accounts must exist (get_wallet raises AccountNotFoundError)
        sender = self.get_wallet(from_id)
        receiver = self.get_wallet(to_id)

        # 4. Sender must have enough money
        if sender.balance_cents < amount_cents:
            raise InsufficientFundsError(
                f"'{from_id}' has {sender.balance_cents} cents, "
                f"needs {amount_cents} cents"
            )

        # 5. All checks passed -> only NOW modify balances
        sender.balance_cents -= amount_cents
        receiver.balance_cents += amount_cents