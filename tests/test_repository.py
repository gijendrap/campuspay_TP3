
"""Cycle 2: Tests for WalletRepository and atomic transaction guarantees.

Lead Test Engineer: Student B
Lead Implementation Engineer: Student C

Workflow (TDD Ping-Pong):
1. Student B writes failing tests (RED) in this file using the fixtures in conftest.py.
2. Git commit: `test(cycle2): add tests for repo storage and atomic transfers`
3. Student C pulls changes and writes minimal code in `src/campuspay/repository.py` to make them pass (GREEN).
4. Git commit: `feat(cycle2): implement WalletRepository in-memory store and transfers`
"""

import pytest
from campuspay.exceptions import (
    AccountNotFoundError,
    DuplicateAccountError,
    InsufficientFundsError,
)
from campuspay.wallet import Wallet
from campuspay.repository import WalletRepository


# ==============================================================================
# Task 2.1: Basic Persistence Tests (Student B)
# ==============================================================================

def test_new_repository_is_empty():
    """A freshly created repository contains no accounts."""
    repo = WalletRepository()

    assert repo.count() == 0


def test_add_and_get_wallet(empty_repo):
    """Verify storing and retrieving a wallet from the repository."""
    w1 = Wallet("test.student", 3000, "standard")

    empty_repo.add_wallet(w1)
    retrieved = empty_repo.get_wallet("test.student")

    assert retrieved.balance_cents == 3000
    assert retrieved.student_id == "test.student"
    assert empty_repo.count() == 1


def test_add_duplicate_wallet_raises(empty_repo):
    """Verify that adding two wallets with the same student_id raises DuplicateAccountError."""
    empty_repo.add_wallet(Wallet("dup.student", 1000))

    with pytest.raises(DuplicateAccountError):
        empty_repo.add_wallet(Wallet("dup.student", 2000))

    # The original wallet must not be overwritten
    assert empty_repo.get_wallet("dup.student").balance_cents == 1000
    assert empty_repo.count() == 1


def test_get_nonexistent_wallet_raises(empty_repo):
    """Verify that querying an unknown student_id raises AccountNotFoundError."""
    with pytest.raises(AccountNotFoundError):
        empty_repo.get_wallet("unknown.student")


def test_clear_removes_all_wallets(funded_repo):
    """Verify that clear() empties the repository."""
    assert funded_repo.count() == 2

    funded_repo.clear()

    assert funded_repo.count() == 0


# ==============================================================================
# Task 2.2: Transfer & Transaction Integrity Tests (Student B)
# ==============================================================================

def test_transfer_success(funded_repo):
    """Verify that a valid transfer moves money from sender to receiver accurately.

    funded_repo contains:
      - 'alice.epita' : 5000 cents
      - 'bob.epita'   : 2000 cents
    """
    funded_repo.transfer("alice.epita", "bob.epita", 1500)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 3500
    assert funded_repo.get_wallet("bob.epita").balance_cents == 3500


def test_transfer_exact_balance_allowed(funded_repo):
    """Edge case: sender can transfer their entire balance (>= rule, not >)."""
    funded_repo.transfer("bob.epita", "alice.epita", 2000)

    assert funded_repo.get_wallet("bob.epita").balance_cents == 0
    assert funded_repo.get_wallet("alice.epita").balance_cents == 7000


def test_transfer_insufficient_funds_leaves_balances_untouched(funded_repo):
    """Verify ATOMICITY: When sender lacks funds, InsufficientFundsError is raised

    AND both accounts retain their EXACT original balance without deduction.
    """
    with pytest.raises(InsufficientFundsError):
        funded_repo.transfer("bob.epita", "alice.epita", 9999)

    # CRUCIAL CHECKS: no partial debit / credit
    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000
    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000


@pytest.mark.parametrize("bad_amount", [-500, 0])
def test_transfer_non_positive_amount_raises(funded_repo, bad_amount):
    """Verify that transferring a negative or zero amount raises ValueError."""
    with pytest.raises(ValueError, match="positive"):
        funded_repo.transfer("alice.epita", "bob.epita", bad_amount)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000
    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000


def test_transfer_to_self_raises(funded_repo):
    """Verify that transferring to the exact same account raises ValueError."""
    with pytest.raises(ValueError, match="same"):
        funded_repo.transfer("alice.epita", "alice.epita", 500)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000


def test_transfer_unknown_sender_raises(funded_repo):
    """Verify that transferring FROM an unregistered account raises AccountNotFoundError."""
    with pytest.raises(AccountNotFoundError):
        funded_repo.transfer("ghost.user", "alice.epita", 500)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000


def test_transfer_unknown_receiver_raises(funded_repo):
    """Verify that transferring TO an unregistered account raises AccountNotFoundError
    and the sender is NOT debited."""
    with pytest.raises(AccountNotFoundError):
        funded_repo.transfer("alice.epita", "ghost.user", 500)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000