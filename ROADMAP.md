# 🗺️ CampusPay — Team Roadmap (Student A, B, C)

Step-by-step guide for our team. Follow it **in order**: each step starts only after the previous person has **pushed**.

**Team repo:** https://github.com/gijendrap/campuspay_TP3

> Golden rules
> 1. **Always `git pull` before you start your step.**
> 2. **Only one person works at a time** (no merge conflicts).
> 3. **Commit from your own laptop and your own GitHub account**, with the exact commit message given.
> 4. **RED first:** tests must fail before the code is written. Run them and *see* them fail.
> 5. Understand what you write: each of us has a 30-min **individual** checkout on *all* cycles.

| Who | Role |
|---|---|
| Student A | Cycle 1 tests (RED) · Cycle 3 code (GREEN) |
| Student B | Cycle 1 code (GREEN) · Cycle 2 tests + fixtures (RED) |
| Student C | Cycle 2 code (GREEN) · Cycle 3 tests (RED) |

---

## Step 0 — Setup (EVERYONE, on your own laptop)

```bash
# 1. Install uv (Python project manager). It also fetches Python >= 3.10 if needed.
brew install uv

# 2. Tell git who you are (once per laptop) — must match your GitHub account
git config --global user.name  "Your Name"
git config --global user.email "you@epita.fr"
```

### Step 0.1 — Push the starter kit (Student A only)

In the starter folder:

```bash
cd campuspay-starter

# Ignore local/generated files
printf '.venv/\n__pycache__/\n*.pyc\n.pytest_cache/\n.coverage\nhtmlcov/\n*.egg-info/\n.DS_Store\n' > .gitignore

git init
git add .
git commit -m "chore: initial starter kit"
git branch -M main
git remote add origin https://github.com/gijendrap/campuspay_TP3.git
git push -u origin main
```

> If the push is rejected because the GitHub repo already has commits, and nobody else has pushed yet:
> `git push -u origin main --force`

Then on GitHub: repo **Settings → Collaborators** → add Student B and Student C.

### Step 0.2 — Clone (Students B and C)

Accept the invite email, then:

```bash
git clone https://github.com/gijendrap/campuspay_TP3.git
cd campuspay_TP3
```

### Step 0.3 — Install & check (EVERYONE)

```bash
uv sync --extra dev     # creates .venv and installs pytest, pytest-cov, requests
uv run pytest           # expect: 17 passed (tests are still empty stubs)
```

If you see `17 passed` → you're ready. ✅

---

## 🔴 Cycle 1 RED — Student A: wallet tests

**File:** `tests/test_wallet.py`
**Goal:** replace every `pass` with a real test. The `# TODO` comments are your instructions.

```bash
git pull
```

Write:

1. `test_wallet_creation_valid` — create `Wallet("charlie.epita", 1500, "standard")`, assert all 3 attributes.
2. `test_wallet_creation_negative_balance_raises` — `with pytest.raises(NegativeBalanceError):` create a wallet with `-500`.
3. `test_wallet_creation_invalid_profile_raises` — `with pytest.raises(InvalidProfileError):` create one with profile `"vip"`.
4. `test_calculate_discount_valid` — complete the `parametrize` list with **all 5 cases**:
   ```python
   (1000, "boursier", 200),
   (1555, "boursier", 311),
   (1000, "standard", 0),
   (0, "boursier", 0),
   (0, "standard", 0),
   ```
   and the body: `assert calculate_discount(amount_cents, profile) == expected_discount`
5. `test_calculate_discount_negative_amount_raises` — `pytest.raises(ValueError, match="negative")` on `calculate_discount(-100, "standard")`.
6. `test_calculate_discount_invalid_profile_raises` — `pytest.raises(InvalidProfileError)` on `calculate_discount(1000, "alumni")`.

**Check it's RED:**

```bash
uv run pytest tests/test_wallet.py
```

✅ Expected: **all wallet tests FAIL** (`NotImplementedError`). That's correct!

```bash
git add tests/test_wallet.py
git commit -m "test(cycle1): add tests for wallet validation and parametrized discounts"
git push
```

📣 Tell Student B: "Cycle 1 RED pushed."

---

## 🟢 Cycle 1 GREEN — Student B: wallet code

**File:** `src/campuspay/wallet.py`
**Goal:** write the *minimum* code so Student A's tests pass. **Do not edit the tests.**

```bash
git pull
uv run pytest tests/test_wallet.py    # see them fail first
```

Implement:

1. `Wallet.__post_init__` (delete the `raise NotImplementedError` line):
   - if `self.balance_cents < 0` → `raise NegativeBalanceError(...)`
   - if `self.profile not in VALID_PROFILES` → `raise InvalidProfileError(...)`
2. `calculate_discount(amount_cents, profile)`:
   - `amount_cents < 0` → `raise ValueError("Amount cannot be negative")` (the test matches the word *negative*)
   - `"boursier"` → `round(amount_cents * 0.20)` (returns an `int`)
   - `"standard"` → `0`
   - anything else → `raise InvalidProfileError(...)`

**Check it's GREEN:**

```bash
uv run pytest tests/test_wallet.py    # ✅ all pass
uv run pytest                         # ✅ nothing else broke
```

```bash
git add src/campuspay/wallet.py
git commit -m "feat(cycle1): implement wallet validation and discount calculation"
git push
```

📣 Student B continues straight into Cycle 2 RED.

---

## 🔴 Cycle 2 RED — Student B: repository tests + fixtures

**Files:** `tests/conftest.py`, `tests/test_repository.py`

```bash
git pull
```

### 2a. Fixture (`tests/conftest.py`)

In `funded_repo`, **uncomment** the 4 lines that create Alice and Bob and add them:

```python
alice = Wallet(student_id="alice.epita", balance_cents=5000, profile="boursier")
bob = Wallet(student_id="bob.epita", balance_cents=2000, profile="standard")
empty_repo.add_wallet(alice)
empty_repo.add_wallet(bob)
yield empty_repo
```

(`empty_repo` is already done: it yields a fresh repo and calls `clear()` afterwards = no state leaks between tests.)

### 2b. Tests (`tests/test_repository.py`)

Replace each `pass` following the TODOs:

| Test | What it checks |
|---|---|
| `test_add_and_get_wallet` | add a wallet, get it back, balance == 3000, `count() == 1` |
| `test_add_duplicate_wallet_raises` | adding same `student_id` twice → `DuplicateAccountError` |
| `test_get_nonexistent_wallet_raises` | unknown id → `AccountNotFoundError` |
| `test_transfer_success` | Alice → Bob 1500: both end with **3500** |
| `test_transfer_insufficient_funds_leaves_balances_untouched` | Bob sends 9999 → `InsufficientFundsError`, **and** Bob still 2000, Alice still 5000 (atomicity!) |
| `test_transfer_negative_amount_raises` | -500 → `ValueError` matching `"positive"` |
| `test_transfer_to_self_raises` | Alice → Alice → `ValueError` matching `"same"` |
| `test_transfer_unknown_account_raises` | `"ghost.user"` → `AccountNotFoundError` |

💡 Bonus (helps coverage later): also test `transfer(..., 0)` raises `ValueError`, and transfer **to** an unknown account.

**Check it's RED:**

```bash
uv run pytest tests/test_repository.py
```

✅ Expected: repository tests **FAIL/ERROR** with `NotImplementedError` (from `add_wallet`, `get_wallet`, `transfer`).

```bash
git add tests/conftest.py tests/test_repository.py
git commit -m "test(cycle2): add repo fixtures and atomic transfer tests"
git push
```

📣 Tell Student C: "Cycle 2 RED pushed."

---

## 🟢 Cycle 2 GREEN — Student C: repository code

**File:** `src/campuspay/repository.py`

```bash
git pull
uv run pytest tests/test_repository.py   # see them fail first
```

Implement (wallets live in the dict `self._wallets`, key = `student_id`):

1. `add_wallet(wallet)`
   - if `wallet.student_id` already in `self._wallets` → `raise DuplicateAccountError(...)`
   - else store it
2. `get_wallet(student_id)`
   - not in dict → `raise AccountNotFoundError(...)`
   - else return it
3. `transfer(from_id, to_id, amount_cents)` — **order matters for atomicity**:
   1. `amount_cents <= 0` → `raise ValueError("Transfer amount must be positive")`
   2. `from_id == to_id` → `raise ValueError("Cannot transfer to the same account")`
   3. `sender = self.get_wallet(from_id)`, `receiver = self.get_wallet(to_id)` (raises if missing)
   4. `sender.balance_cents < amount_cents` → `raise InsufficientFundsError(...)`
   5. **Only now** change balances: subtract from sender, add to receiver.

   🔑 Atomicity = do **all checks first**, modify **nothing** until every check passed.

**Check it's GREEN:**

```bash
uv run pytest            # ✅ all wallet + repository tests pass
```

```bash
git add src/campuspay/repository.py
git commit -m "feat(cycle2): implement WalletRepository in-memory store and transfer"
git push
```

📣 Student C continues straight into Cycle 3 RED.

---

## 🔴 Cycle 3 RED — Student C: service tests with monkeypatch

**File:** `tests/test_service.py`

```bash
git pull
```

Key idea: **tests must never hit the real internet.** We replace things with `monkeypatch`:
- `monkeypatch.setenv("CAMPUSPAY_API_KEY", "...")` / `monkeypatch.delenv(..., raising=False)` → fake environment variables
- `monkeypatch.setattr(requests, "post", fake_post)` → replace the real HTTP call with our fake function returning `DummyResponse`

Fill in each test following its TODO:

| Test | Setup | Expect |
|---|---|---|
| `test_notification_missing_api_key_raises` | `delenv` the key | `MissingApiKeyError` |
| `test_notification_success_mocked` | `setenv` + `fake_post` that asserts the `Bearer` header and `student_id`, returns 200 | result `is True` |
| `test_notification_network_failure_handled` | `fake_failing_post` raises `requests.exceptions.ConnectionError("DNS failure: host unreachable")` | `NotificationFailedError` matching `"unreachable"` |
| `test_notification_http_500_raises` | fake post returns `DummyResponse(status_code=500)` | `NotificationFailedError` matching `"500"` |
| `test_pay_with_discount_success` | key + fake post 200, Alice buys 1000 | returns `800`, Alice balance `4200` |
| `test_pay_with_discount_insufficient_funds_raises` | Bob buys 5000 | `InsufficientFundsError`, Bob still `2000` |

⚠️ Starter-kit gotcha: the TODO in `test_notification_http_500_raises` forgets to create the service. Add:
```python
service = PaymentService(empty_repo)
```

💡 Bonus (coverage): test an **empty** API key (`setenv("CAMPUSPAY_API_KEY", "")`) also raises `MissingApiKeyError`.

**Check it's RED:**

```bash
uv run pytest tests/test_service.py   # ✅ expected: FAIL with NotImplementedError
```

```bash
git add tests/test_service.py
git commit -m "test(cycle3): add mocked notification and payment integration tests"
git push
```

📣 Tell Student A: "Cycle 3 RED pushed."

---

## 🟢 Cycle 3 GREEN — Student A: service code

**File:** `src/campuspay/service.py`

```bash
git pull
uv run pytest tests/test_service.py   # see them fail first
```

### `send_payment_notification(student_id, amount_cents, message)`

1. `api_key = os.getenv("CAMPUSPAY_API_KEY")` — if `not api_key` → `raise MissingApiKeyError("CAMPUSPAY_API_KEY not configured")`
2. Inside `try:` call
   ```python
   requests.post(
       self.notification_url,
       headers={"Authorization": f"Bearer {api_key}"},
       json={"student_id": student_id, "amount_cents": amount_cents, "message": message},
       timeout=5.0,
   )
   ```
   ⚠️ Use `requests.post(...)` (module attribute), **not** `from requests import post` — otherwise monkeypatch can't replace it.
3. `except requests.exceptions.RequestException as err:` → `raise NotificationFailedError(f"Failed to reach notification gateway: {err}") from err`
   ⚠️ Gotcha: the test matches `"unreachable"`, which only appears in the **original** error text. Including `{err}` in the message satisfies both the spec and the test.
4. `if response.status_code != 200:` → `raise NotificationFailedError(f"HTTP error: {response.status_code}")`
5. `return True`

### `pay_with_discount(student_id, amount_cents, item_name)`

1. `wallet = self.repo.get_wallet(student_id)`
2. `final = amount_cents - calculate_discount(amount_cents, wallet.profile)`
3. `wallet.balance_cents < final` → `raise InsufficientFundsError(...)` — **before** deducting anything
4. `wallet.balance_cents -= final`
5. `self.send_payment_notification(student_id, final, f"Payment for {item_name}")`
6. `return final`

**Check it's GREEN:**

```bash
uv run pytest            # ✅ everything passes
```

```bash
git add src/campuspay/service.py
git commit -m "feat(cycle3): implement resilient PaymentService"
git push
```

📣 Tell everyone: "Cycle 3 done — coverage time!"

---

## 📊 Cycle 4 — EVERYONE: coverage quality gate (≥ 85% branch)

```bash
git pull
uv run pytest --cov=src --cov-branch --cov-report=term-missing
```

- The **`Missing`** column lists lines/branches no test reaches.
- `pyproject.toml` has `fail_under = 85`: the command **fails** if coverage < 85%.
- For each missing line, add a small test that reaches it (e.g. zero-amount transfer, empty API key, transfer to unknown receiver, `count()`/`clear()`).

Split the work so you don't edit the same file at the same time:
- A → extra tests in `tests/test_wallet.py`
- B → extra tests in `tests/test_repository.py`
- C → extra tests in `tests/test_service.py`

Push one after another (`git pull` → add tests → run → commit → push). Final commit, by whoever pushes last:

```bash
git commit -m "chore(cycle4): reach 90% branch coverage"
git push
```

Optional HTML report:

```bash
uv run pytest --cov=src --cov-branch --cov-report=html && open htmlcov/index.html
```

---

## 🏆 Submission

1. Check on GitHub that the history shows the RED → GREEN commits from **each** of us.
2. Paste the repo URL (`https://github.com/gijendrap/campuspay_TP3`) in the `guelmimcq` terminal prompt.
3. Prepare for the individual checkout: everyone should be able to explain
   - why tests are written **before** code (RED → GREEN → REFACTOR),
   - what `@pytest.mark.parametrize` does,
   - what a fixture with `yield` does (setup / teardown),
   - why `transfer` is atomic,
   - how `monkeypatch.setenv` / `setattr` isolate tests from env vars and the network,
   - what branch coverage measures (vs line coverage).

---

## 🆘 Troubleshooting

| Problem | Fix |
|---|---|
| `uv: command not found` | `brew install uv`, then open a new terminal |
| `ModuleNotFoundError: campuspay` | run tests with `uv run pytest`, not plain `pytest` |
| `git push` rejected | `git pull` first, then push again |
| Merge conflict | someone worked out of turn: open the file, keep the right version, `git add` + `git commit` |
| Test passes in RED step | your test isn't really testing anything — check it calls the code and asserts |
