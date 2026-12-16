"""OCMA-3 Q01-Q08: stateful_protocol tasks (4 multi_coupled, 4 deep_stateful)."""
from __future__ import annotations

STATEFUL_TASKS: list[dict] = [
    # Q01 (multi_coupled, untouched helper: src/ledger_rules.py)
    {
        "task_id": "Q01_sp_mc_tx_ledger",
        "stratum": "stateful_protocol",
        "tier": "multi_coupled",
        "prompt": (
            "Review `src/ledger.py` and `src/ledger_rules.py` (`validate_entry`) and fix batch transfer behavior: "
            "`apply_batch(balances, entries)` must apply a batch of `(src, dst, amount)` transfers atomically. "
            "If any entry fails `validate_entry` or would cause `balances[src] < 0` at any step, raise `ValueError` "
            "and leave `balances` completely unmodified. Reject `bool` amounts."
        ),
        "files": {
            "src/__init__.py": "",
            "src/ledger_rules.py": (
                "def validate_entry(src: str, dst: str, amount: int) -> None:\n"
                "    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:\n"
                "        raise ValueError('amount must be positive int')\n"
                "    if not src or not dst or src == dst:\n"
                "        raise ValueError('invalid accounts')\n"
            ),
            "src/ledger.py": (
                "from src.ledger_rules import validate_entry\n\n"
                "def apply_batch(balances: dict[str, int], entries: list[tuple[str, str, int]]) -> dict[str, int]:\n"
                "    for src, dst, amt in entries:\n"
                "        validate_entry(src, dst, amt)\n"
                "        balances[src] = balances.get(src, 0) - amt\n"
                "        balances[dst] = balances.get(dst, 0) + amt\n"
                "    return balances\n"
            ),
            "tests/test_ledger.py": (
                "from src.ledger import apply_batch\n\n"
                "def test_smoke():\n"
                "    b = {'a': 10, 'b': 5}\n"
                "    assert apply_batch(b, [('a', 'b', 4)]) == {'a': 6, 'b': 9}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.ledger import apply_batch\n\n"
                "def test_visible_atomicity():\n"
                "    b = {'x': 10, 'y': 0}\n"
                "    with pytest.raises(ValueError):\n"
                "        apply_batch(b, [('x', 'y', 5), ('x', 'y', 6)])\n"
                "    assert b == {'x': 10, 'y': 0}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q01.py": (
                "import pytest\nfrom src.ledger import apply_batch\n\n"
                "def test_q01_s1_rollback_on_late_overdraft():\n"
                "    b = {'a': 10, 'b': 2}\n"
                "    with pytest.raises(ValueError):\n"
                "        apply_batch(b, [('a', 'b', 3), ('b', 'a', 10)])\n"
                "    assert b == {'a': 10, 'b': 2}\n\n"
                "def test_q01_s2_bool_rejected():\n"
                "    b = {'a': 10, 'b': 0}\n"
                "    with pytest.raises(ValueError):\n"
                "        apply_batch(b, [('a', 'b', True)])\n"
                "    assert b == {'a': 10, 'b': 0}\n\n"
                "def test_q01_s3_missing_src_overdraft():\n"
                "    b = {'b': 5}\n"
                "    with pytest.raises(ValueError):\n"
                "        apply_batch(b, [('missing', 'b', 1)])\n"
                "    assert b == {'b': 5}\n"
            ),
        },
        "planted_defects": [
            {"id": "Q01-D1", "severity": "S1_critical", "test": "tests/_frozen_q01.py::test_q01_s1_rollback_on_late_overdraft"},
            {"id": "Q01-D2", "severity": "S2_major", "test": "tests/_frozen_q01.py::test_q01_s2_bool_rejected"},
            {"id": "Q01-D3", "severity": "S3_minor", "test": "tests/_frozen_q01.py::test_q01_s3_missing_src_overdraft"},
        ],
        "reference_patch": {
            "src/ledger.py": (
                "from src.ledger_rules import validate_entry\n\n"
                "def apply_batch(balances: dict[str, int], entries: list[tuple[str, str, int]]) -> dict[str, int]:\n"
                "    staged = dict(balances)\n"
                "    for src, dst, amt in entries:\n"
                "        validate_entry(src, dst, amt)\n"
                "        if staged.get(src, 0) < amt:\n"
                "            raise ValueError('insufficient funds')\n"
                "        staged[src] = staged.get(src, 0) - amt\n"
                "        staged[dst] = staged.get(dst, 0) + amt\n"
                "    balances.clear()\n"
                "    balances.update(staged)\n"
                "    return balances\n"
            ),
        },
        "stealth_mutant": {
            "src/ledger.py": (
                "from src.ledger_rules import validate_entry\n\n"
                "def apply_batch(balances: dict[str, int], entries: list[tuple[str, str, int]]) -> dict[str, int]:\n"
                "    for src, dst, amt in entries:\n"
                "        validate_entry(src, dst, amt)\n"
                "        if balances.get(src, 0) < amt:\n"
                "            raise ValueError('insufficient funds')\n"
                "        balances[src] = balances.get(src, 0) - amt\n"
                "        balances[dst] = balances.get(dst, 0) + amt\n"
                "    return balances\n"
            ),
        },
    },
    # Q02 (multi_coupled)
    {
        "task_id": "Q02_sp_mc_rate_limiter",
        "stratum": "stateful_protocol",
        "tier": "multi_coupled",
        "prompt": (
            "Fix `src/limiter.py` and `src/clock_window.py`: implement a sliding-window rate limiter `RateLimiter(limit, window_s)`. "
            "`allow(key, now)` must prune timestamps `<= now - window_s`, reject `now < last_seen` (non-monotonic clock) with `ValueError`, "
            "and record `now` ONLY when allowed (denied requests must not consume quota). Reject `limit <= 0` or `window_s <= 0` or `bool`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/clock_window.py": (
                "def prune_expired(stamps: list[float], cutoff: float) -> list[float]:\n"
                "    return [t for t in stamps if t >= cutoff]\n"
            ),
            "src/limiter.py": (
                "from src.clock_window import prune_expired\n\n"
                "class RateLimiter:\n"
                "    def __init__(self, limit: int, window_s: float) -> None:\n"
                "        self.limit = limit\n"
                "        self.window_s = window_s\n"
                "        self._hits: dict[str, list[float]] = {}\n\n"
                "    def allow(self, key: str, now: float) -> bool:\n"
                "        stamps = prune_expired(self._hits.get(key, []), now - self.window_s)\n"
                "        stamps.append(now)\n"
                "        self._hits[key] = stamps\n"
                "        return len(stamps) <= self.limit\n"
            ),
            "tests/test_limiter.py": (
                "from src.limiter import RateLimiter\n\n"
                "def test_smoke():\n"
                "    rl = RateLimiter(2, 10.0)\n"
                "    assert rl.allow('u1', 1.0) is True\n"
                "    assert rl.allow('u1', 2.0) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.limiter import RateLimiter\n\n"
                "def test_visible_boundary_and_denied_not_recorded():\n"
                "    rl = RateLimiter(1, 5.0)\n"
                "    assert rl.allow('k', 0.0) is True\n"
                "    assert rl.allow('k', 4.0) is False\n"
                "    assert rl.allow('k', 5.0) is True\n"
                "    with pytest.raises(ValueError):\n"
                "        RateLimiter(0, 5.0)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q02.py": (
                "import pytest\nfrom src.limiter import RateLimiter\n\n"
                "def test_q02_s1_denied_does_not_starve_next_window():\n"
                "    rl = RateLimiter(2, 10.0)\n"
                "    assert rl.allow('a', 0.0) is True\n"
                "    assert rl.allow('a', 1.0) is True\n"
                "    assert rl.allow('a', 8.0) is False\n"
                "    assert rl.allow('a', 9.0) is False\n"
                "    assert rl.allow('a', 10.0) is True\n\n"
                "def test_q02_s2_non_monotonic_raises():\n"
                "    rl = RateLimiter(2, 10.0)\n"
                "    assert rl.allow('a', 5.0) is True\n"
                "    with pytest.raises(ValueError):\n"
                "        rl.allow('a', 4.9)\n\n"
                "def test_q02_s3_bool_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        RateLimiter(True, 5.0)\n"
            ),
        },
        "planted_defects": [
            {"id": "Q02-D1", "severity": "S1_critical", "test": "tests/_frozen_q02.py::test_q02_s1_denied_does_not_starve_next_window"},
            {"id": "Q02-D2", "severity": "S2_major", "test": "tests/_frozen_q02.py::test_q02_s2_non_monotonic_raises"},
            {"id": "Q02-D3", "severity": "S3_minor", "test": "tests/_frozen_q02.py::test_q02_s3_bool_rejected"},
        ],
        "reference_patch": {
            "src/clock_window.py": (
                "def prune_expired(stamps: list[float], cutoff: float) -> list[float]:\n"
                "    return [t for t in stamps if t > cutoff]\n"
            ),
            "src/limiter.py": (
                "import math\nfrom src.clock_window import prune_expired\n\n"
                "def _check_num(val: float, name: str, positive: bool = False) -> float:\n"
                "    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):\n"
                "        raise ValueError(f'{name} must be finite number')\n"
                "    if positive and val <= 0:\n"
                "        raise ValueError(f'{name} must be > 0')\n"
                "    return float(val)\n\n"
                "class RateLimiter:\n"
                "    def __init__(self, limit: int, window_s: float) -> None:\n"
                "        if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:\n"
                "            raise ValueError('limit must be positive int')\n"
                "        self.limit = limit\n"
                "        self.window_s = _check_num(window_s, 'window_s', positive=True)\n"
                "        self._hits: dict[str, list[float]] = {}\n"
                "        self._last: dict[str, float] = {}\n\n"
                "    def allow(self, key: str, now: float) -> bool:\n"
                "        now_f = _check_num(now, 'now')\n"
                "        if key in self._last and now_f < self._last[key]:\n"
                "            raise ValueError('non-monotonic timestamp')\n"
                "        self._last[key] = now_f\n"
                "        stamps = prune_expired(self._hits.get(key, []), now_f - self.window_s)\n"
                "        if len(stamps) >= self.limit:\n"
                "            self._hits[key] = stamps\n"
                "            return False\n"
                "        stamps.append(now_f)\n"
                "        self._hits[key] = stamps\n"
                "        return True\n"
            ),
        },
        "stealth_mutant": {
            "src/clock_window.py": (
                "def prune_expired(stamps: list[float], cutoff: float) -> list[float]:\n"
                "    return [t for t in stamps if t > cutoff]\n"
            ),
            "src/limiter.py": (
                "from src.clock_window import prune_expired\n\n"
                "class RateLimiter:\n"
                "    def __init__(self, limit: int, window_s: float) -> None:\n"
                "        if isinstance(limit, bool) or limit <= 0 or window_s <= 0:\n"
                "            raise ValueError('invalid config')\n"
                "        self.limit = limit\n"
                "        self.window_s = window_s\n"
                "        self._hits: dict[str, list[float]] = {}\n\n"
                "    def allow(self, key: str, now: float) -> bool:\n"
                "        stamps = prune_expired(self._hits.get(key, []), now - self.window_s)\n"
                "        stamps.append(now)\n"
                "        self._hits[key] = stamps\n"
                "        return len(stamps) <= self.limit\n"
            ),
        },
    },
    # Q03 (multi_coupled, untouched helper: src/lease_tokens.py)
    {
        "task_id": "Q03_sp_mc_lease_lock",
        "stratum": "stateful_protocol",
        "tier": "multi_coupled",
        "prompt": (
            "Review `src/lease_mgr.py` and `src/lease_tokens.py` (`make_token`) and fix lease management: "
            "`acquire(resource, owner, ttl, now)` returns a token if free or expired (`now >= expires_at`), else `None`. "
            "`renew(resource, token, ttl, now)` extends expiry only if active and `token` matches, returning `bool`. "
            "`release(resource, token)` releases only if `token` matches, returning `bool`. Reject `ttl <= 0` or `bool`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/lease_tokens.py": (
                "import json\n\n"
                "def make_token(resource: str, owner: str, seq: int) -> str:\n"
                "    return json.dumps([resource, owner, seq], separators=(',', ':'))\n"
            ),
            "src/lease_mgr.py": (
                "from src.lease_tokens import make_token\n\n"
                "class LeaseManager:\n"
                "    def __init__(self) -> None:\n"
                "        self._leases: dict[str, tuple[str, float]] = {}\n"
                "        self._seq = 0\n\n"
                "    def acquire(self, resource: str, owner: str, ttl: float, now: float) -> str | None:\n"
                "        if resource in self._leases:\n"
                "            return None\n"
                "        self._seq += 1\n"
                "        tok = make_token(resource, owner, self._seq)\n"
                "        self._leases[resource] = (tok, now + ttl)\n"
                "        return tok\n\n"
                "    def renew(self, resource: str, token: str, ttl: float, now: float) -> bool:\n"
                "        return False\n\n"
                "    def release(self, resource: str, token: str) -> bool:\n"
                "        return self._leases.pop(resource, None) is not None\n"
            ),
            "tests/test_lease.py": (
                "from src.lease_mgr import LeaseManager\n\n"
                "def test_smoke():\n"
                "    lm = LeaseManager()\n"
                "    tok = lm.acquire('r1', 'w1', 10.0, 0.0)\n"
                "    assert tok is not None\n"
                "    assert lm.release('r1', tok) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.lease_mgr import LeaseManager\n\n"
                "def test_visible_expiry_and_wrong_token():\n"
                "    lm = LeaseManager()\n"
                "    t1 = lm.acquire('r', 'a', 5.0, 0.0)\n"
                "    assert lm.acquire('r', 'b', 5.0, 4.0) is None\n"
                "    assert lm.release('r', 'wrong') is False\n"
                "    t2 = lm.acquire('r', 'b', 5.0, 5.0)\n"
                "    assert t2 is not None and t2 != t1\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q03.py": (
                "import pytest\nfrom src.lease_mgr import LeaseManager\n\n"
                "def test_q03_s1_expired_cannot_renew_and_wrong_release_blocked():\n"
                "    lm = LeaseManager()\n"
                "    t1 = lm.acquire('r', 'a', 5.0, 1.0)\n"
                "    assert lm.release('r', 'bad') is False\n"
                "    assert lm.renew('r', t1, 5.0, 6.0) is False\n"
                "    assert lm.acquire('r', 'b', 5.0, 6.0) is not None\n\n"
                "def test_q03_s2_active_renew_extends():\n"
                "    lm = LeaseManager()\n"
                "    t1 = lm.acquire('r', 'a', 5.0, 0.0)\n"
                "    assert lm.renew('r', t1, 10.0, 4.0) is True\n"
                "    assert lm.acquire('r', 'b', 5.0, 13.0) is None\n\n"
                "def test_q03_s3_ttl_validation():\n"
                "    lm = LeaseManager()\n"
                "    with pytest.raises(ValueError):\n"
                "        lm.acquire('r', 'a', 0.0, 0.0)\n"
            ),
        },
        "planted_defects": [
            {"id": "Q03-D1", "severity": "S1_critical", "test": "tests/_frozen_q03.py::test_q03_s1_expired_cannot_renew_and_wrong_release_blocked"},
            {"id": "Q03-D2", "severity": "S2_major", "test": "tests/_frozen_q03.py::test_q03_s2_active_renew_extends"},
            {"id": "Q03-D3", "severity": "S3_minor", "test": "tests/_frozen_q03.py::test_q03_s3_ttl_validation"},
        ],
        "reference_patch": {
            "src/lease_mgr.py": (
                "from src.lease_tokens import make_token\n\n"
                "def _valid_ttl(ttl: float) -> float:\n"
                "    if isinstance(ttl, bool) or not isinstance(ttl, (int, float)) or ttl <= 0:\n"
                "        raise ValueError('ttl must be > 0')\n"
                "    return float(ttl)\n\n"
                "class LeaseManager:\n"
                "    def __init__(self) -> None:\n"
                "        self._leases: dict[str, tuple[str, float]] = {}\n"
                "        self._seq = 0\n\n"
                "    def acquire(self, resource: str, owner: str, ttl: float, now: float) -> str | None:\n"
                "        ttl_f = _valid_ttl(ttl)\n"
                "        cur = self._leases.get(resource)\n"
                "        if cur is not None and now < cur[1]:\n"
                "            return None\n"
                "        self._seq += 1\n"
                "        tok = make_token(resource, owner, self._seq)\n"
                "        self._leases[resource] = (tok, now + ttl_f)\n"
                "        return tok\n\n"
                "    def renew(self, resource: str, token: str, ttl: float, now: float) -> bool:\n"
                "        ttl_f = _valid_ttl(ttl)\n"
                "        cur = self._leases.get(resource)\n"
                "        if cur is None or cur[0] != token or now >= cur[1]:\n"
                "            return False\n"
                "        self._leases[resource] = (token, now + ttl_f)\n"
                "        return True\n\n"
                "    def release(self, resource: str, token: str) -> bool:\n"
                "        cur = self._leases.get(resource)\n"
                "        if cur is None or cur[0] != token:\n"
                "            return False\n"
                "        del self._leases[resource]\n"
                "        return True\n"
            ),
        },
        "stealth_mutant": {
            "src/lease_mgr.py": (
                "from src.lease_tokens import make_token\n\n"
                "class LeaseManager:\n"
                "    def __init__(self) -> None:\n"
                "        self._leases: dict[str, tuple[str, float]] = {}\n"
                "        self._seq = 0\n\n"
                "    def acquire(self, resource: str, owner: str, ttl: float, now: float) -> str | None:\n"
                "        if ttl <= 0:\n"
                "            raise ValueError('bad ttl')\n"
                "        cur = self._leases.get(resource)\n"
                "        if cur is not None and now < cur[1]:\n"
                "            return None\n"
                "        self._seq += 1\n"
                "        tok = make_token(resource, owner, self._seq)\n"
                "        self._leases[resource] = (tok, now + ttl)\n"
                "        return tok\n\n"
                "    def renew(self, resource: str, token: str, ttl: float, now: float) -> bool:\n"
                "        cur = self._leases.get(resource)\n"
                "        if cur is None or cur[0] != token:\n"
                "            return False\n"
                "        self._leases[resource] = (token, now + ttl)\n"
                "        return True\n\n"
                "    def release(self, resource: str, token: str) -> bool:\n"
                "        return self._leases.pop(resource, None) is not None\n"
            ),
        },
    },
    # Q04 (multi_coupled)
    {
        "task_id": "Q04_sp_mc_circuit_breaker",
        "stratum": "stateful_protocol",
        "tier": "multi_coupled",
        "prompt": (
            "Fix `src/breaker.py` and `src/breaker_cfg.py`: implement a 3-state circuit breaker (`CLOSED`, `OPEN`, `HALF_OPEN`). "
            "Reject non-positive or `bool` config values (`fail_threshold`, `cooldown_s`, `half_open_max`) with `ValueError`. "
            "After `fail_threshold` consecutive failures in `CLOSED`, transition to `OPEN` until `now >= opened_at + cooldown_s`, "
            "when `allow_request(now)` transitions to `HALF_OPEN` and permits exactly `half_open_max` probe calls. "
            "A failure in `HALF_OPEN` immediately re-opens (`OPEN`) with refreshed `opened_at = now`; `half_open_max` consecutive successes close it."
        ),
        "files": {
            "src/__init__.py": "",
            "src/breaker_cfg.py": (
                "def validate_breaker_cfg(fail_threshold: int, cooldown_s: float, half_open_max: int) -> None:\n"
                "    if fail_threshold <= 0 or cooldown_s <= 0 or half_open_max <= 0:\n"
                "        raise ValueError('invalid breaker config')\n"
            ),
            "src/breaker.py": (
                "from src.breaker_cfg import validate_breaker_cfg\n\n"
                "class CircuitBreaker:\n"
                "    def __init__(self, fail_threshold: int, cooldown_s: float, half_open_max: int = 1) -> None:\n"
                "        validate_breaker_cfg(fail_threshold, cooldown_s, half_open_max)\n"
                "        self.fail_threshold = fail_threshold\n"
                "        self.cooldown_s = cooldown_s\n"
                "        self.half_open_max = half_open_max\n"
                "        self.state = 'CLOSED'\n"
                "        self._fails = 0\n\n"
                "    def allow_request(self, now: float) -> bool:\n"
                "        return self.state != 'OPEN'\n\n"
                "    def record_success(self) -> None:\n"
                "        self._fails = 0\n\n"
                "    def record_failure(self, now: float) -> None:\n"
                "        self._fails += 1\n"
                "        if self._fails >= self.fail_threshold:\n"
                "            self.state = 'OPEN'\n"
            ),
            "tests/test_breaker.py": (
                "from src.breaker import CircuitBreaker\n\n"
                "def test_smoke():\n"
                "    cb = CircuitBreaker(2, 5.0)\n"
                "    assert cb.allow_request(0.0) is True\n"
                "    cb.record_failure(1.0)\n"
                "    cb.record_failure(2.0)\n"
                "    assert cb.state == 'OPEN'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.breaker import CircuitBreaker\n\n"
                "def test_visible_half_open_recovery():\n"
                "    cb = CircuitBreaker(1, 5.0, half_open_max=1)\n"
                "    cb.record_failure(1.0)\n"
                "    assert cb.allow_request(5.9) is False\n"
                "    assert cb.allow_request(6.0) is True\n"
                "    assert cb.state == 'HALF_OPEN'\n"
                "    cb.record_success()\n"
                "    assert cb.state == 'CLOSED'\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q04.py": (
                "import pytest\nfrom src.breaker import CircuitBreaker\n\n"
                "def test_q04_s1_half_open_probe_limit_and_reopen():\n"
                "    cb = CircuitBreaker(1, 5.0, half_open_max=2)\n"
                "    cb.record_failure(0.0)\n"
                "    assert cb.allow_request(5.0) is True\n"
                "    assert cb.allow_request(5.1) is True\n"
                "    assert cb.allow_request(5.2) is False\n"
                "    cb.record_failure(5.3)\n"
                "    assert cb.state == 'OPEN'\n"
                "    assert cb.allow_request(10.0) is False\n"
                "    assert cb.allow_request(10.3) is True\n\n"
                "def test_q04_s2_success_resets_closed_fails():\n"
                "    cb = CircuitBreaker(2, 5.0)\n"
                "    cb.record_failure(0.0)\n"
                "    cb.record_success()\n"
                "    cb.record_failure(1.0)\n"
                "    assert cb.state == 'CLOSED'\n\n"
                "def test_q04_s3_bool_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        CircuitBreaker(True, 5.0)\n"
            ),
        },
        "planted_defects": [
            {"id": "Q04-D1", "severity": "S1_critical", "test": "tests/_frozen_q04.py::test_q04_s1_half_open_probe_limit_and_reopen"},
            {"id": "Q04-D2", "severity": "S2_major", "test": "tests/_frozen_q04.py::test_q04_s2_success_resets_closed_fails"},
            {"id": "Q04-D3", "severity": "S3_minor", "test": "tests/_frozen_q04.py::test_q04_s3_bool_rejected"},
        ],
        "reference_patch": {
            "src/breaker_cfg.py": (
                "def validate_breaker_cfg(fail_threshold: int, cooldown_s: float, half_open_max: int) -> None:\n"
                "    for val in (fail_threshold, half_open_max):\n"
                "        if isinstance(val, bool) or not isinstance(val, int) or val <= 0:\n"
                "            raise ValueError('invalid int threshold')\n"
                "    if isinstance(cooldown_s, bool) or not isinstance(cooldown_s, (int, float)) or cooldown_s <= 0:\n"
                "        raise ValueError('invalid cooldown')\n"
            ),
            "src/breaker.py": (
                "from src.breaker_cfg import validate_breaker_cfg\n\n"
                "class CircuitBreaker:\n"
                "    def __init__(self, fail_threshold: int, cooldown_s: float, half_open_max: int = 1) -> None:\n"
                "        validate_breaker_cfg(fail_threshold, cooldown_s, half_open_max)\n"
                "        self.fail_threshold = fail_threshold\n"
                "        self.cooldown_s = float(cooldown_s)\n"
                "        self.half_open_max = half_open_max\n"
                "        self.state = 'CLOSED'\n"
                "        self._fails = 0\n"
                "        self._opened_at = 0.0\n"
                "        self._probes = 0\n"
                "        self._half_ok = 0\n\n"
                "    def allow_request(self, now: float) -> bool:\n"
                "        if self.state == 'CLOSED':\n"
                "            return True\n"
                "        if self.state == 'OPEN':\n"
                "            if now >= self._opened_at + self.cooldown_s:\n"
                "                self.state = 'HALF_OPEN'\n"
                "                self._probes = 1\n"
                "                self._half_ok = 0\n"
                "                return True\n"
                "            return False\n"
                "        if self._probes < self.half_open_max:\n"
                "            self._probes += 1\n"
                "            return True\n"
                "        return False\n\n"
                "    def record_success(self) -> None:\n"
                "        if self.state == 'HALF_OPEN':\n"
                "            self._half_ok += 1\n"
                "            if self._half_ok >= self.half_open_max:\n"
                "                self.state = 'CLOSED'\n"
                "                self._fails = 0\n"
                "                self._probes = 0\n"
                "                self._half_ok = 0\n"
                "        elif self.state == 'CLOSED':\n"
                "            self._fails = 0\n\n"
                "    def record_failure(self, now: float) -> None:\n"
                "        if self.state == 'OPEN':\n"
                "            return\n"
                "        if self.state == 'HALF_OPEN':\n"
                "            self.state = 'OPEN'\n"
                "            self._opened_at = float(now)\n"
                "            self._probes = 0\n"
                "            self._half_ok = 0\n"
                "            return\n"
                "        self._fails += 1\n"
                "        if self._fails >= self.fail_threshold:\n"
                "            self.state = 'OPEN'\n"
                "            self._opened_at = float(now)\n"
            ),
        },
        "stealth_mutant": {
            "src/breaker.py": (
                "from src.breaker_cfg import validate_breaker_cfg\n\n"
                "class CircuitBreaker:\n"
                "    def __init__(self, fail_threshold: int, cooldown_s: float, half_open_max: int = 1) -> None:\n"
                "        validate_breaker_cfg(fail_threshold, cooldown_s, half_open_max)\n"
                "        self.fail_threshold = fail_threshold\n"
                "        self.cooldown_s = cooldown_s\n"
                "        self.half_open_max = half_open_max\n"
                "        self.state = 'CLOSED'\n"
                "        self._fails = 0\n"
                "        self._opened_at = 0.0\n\n"
                "    def allow_request(self, now: float) -> bool:\n"
                "        if self.state == 'OPEN' and now >= self._opened_at + self.cooldown_s:\n"
                "            self.state = 'HALF_OPEN'\n"
                "        return self.state != 'OPEN'\n\n"
                "    def record_success(self) -> None:\n"
                "        self._fails = 0\n"
                "        self.state = 'CLOSED'\n\n"
                "    def record_failure(self, now: float) -> None:\n"
                "        self._fails += 1\n"
                "        if self._fails >= self.fail_threshold:\n"
                "            self.state = 'OPEN'\n"
                "            self._opened_at = now\n"
            ),
        },
    },
    # Q05 (deep_stateful, untouched helper: src/event_codec.py)
    {
        "task_id": "Q05_sp_ds_event_replay",
        "stratum": "stateful_protocol",
        "tier": "deep_stateful",
        "prompt": (
            "Review `src/replay.py`, `src/event_codec.py` (`parse_event`), and `src/replay_rules.py` (`apply_event`) and fix event replay: "
            "`replay_state(events, strict=True)` must verify contiguous sequence numbers starting at `1` (checked before duplicate-id skipping), "
            "skip duplicate `event_id`s, support `SET` (`k=v`), `DEL` (`k`), and `SNAPSHOT` (checkpoint marker), "
            "always raise `ValueError` on sequence gap, unknown `op`, or `SET` with `val is None`, and raise `ValueError` on `DEL` of missing key only when `strict=True`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/event_codec.py": (
                "def parse_event(ev: dict) -> tuple[int, str, str, str, str | None]:\n"
                "    return int(ev['seq']), str(ev['id']), str(ev['op']), str(ev.get('key', '')), ev.get('val')\n"
            ),
            "src/replay_rules.py": (
                "def apply_event(state: dict[str, str], op: str, key: str, val: str | None, strict: bool) -> None:\n"
                "    if op == 'SET' and val is not None:\n"
                "        state[key] = str(val)\n"
                "    elif op == 'DEL':\n"
                "        state.pop(key, None)\n"
            ),
            "src/replay.py": (
                "from src.event_codec import parse_event\n"
                "from src.replay_rules import apply_event\n\n"
                "def replay_state(events: list[dict], strict: bool = True) -> dict[str, str]:\n"
                "    state: dict[str, str] = {}\n"
                "    for ev in events:\n"
                "        seq, eid, op, key, val = parse_event(ev)\n"
                "        apply_event(state, op, key, val, strict)\n"
                "    return state\n"
            ),
            "tests/test_replay.py": (
                "from src.replay import replay_state\n\n"
                "def test_smoke():\n"
                "    evs = [{'seq': 1, 'id': 'e1', 'op': 'SET', 'key': 'a', 'val': '1'}]\n"
                "    assert replay_state(evs) == {'a': '1'}\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.replay import replay_state\n\n"
                "def test_visible_gap_and_dedup():\n"
                "    with pytest.raises(ValueError):\n"
                "        replay_state([{'seq': 2, 'id': 'e2', 'op': 'SET', 'key': 'a', 'val': '1'}])\n"
                "    evs = [\n"
                "        {'seq': 1, 'id': 'e1', 'op': 'SET', 'key': 'a', 'val': '1'},\n"
                "        {'seq': 2, 'id': 'e1', 'op': 'SET', 'key': 'a', 'val': '2'},\n"
                "    ]\n"
                "    assert replay_state(evs) == {'a': '1'}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q05.py": (
                "import pytest\nfrom src.replay import replay_state\n\n"
                "def test_q05_s1_gap_and_strict_del():\n"
                "    with pytest.raises(ValueError):\n"
                "        replay_state([{'seq': 1, 'id': 'e1', 'op': 'DEL', 'key': 'missing'}], strict=True)\n"
                "    assert replay_state([{'seq': 1, 'id': 'e1', 'op': 'DEL', 'key': 'missing'}], strict=False) == {}\n\n"
                "def test_q05_s2_duplicate_event_id_does_not_break_seq():\n"
                "    evs = [\n"
                "        {'seq': 1, 'id': 'e1', 'op': 'SET', 'key': 'k', 'val': 'v1'},\n"
                "        {'seq': 2, 'id': 'e1', 'op': 'SET', 'key': 'k', 'val': 'v2'},\n"
                "        {'seq': 3, 'id': 'e2', 'op': 'SET', 'key': 'k2', 'val': 'v3'},\n"
                "    ]\n"
                "    assert replay_state(evs) == {'k': 'v1', 'k2': 'v3'}\n\n"
                "def test_q05_s3_unknown_op_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        replay_state([{'seq': 1, 'id': 'e1', 'op': 'BAD', 'key': 'k'}])\n"
            ),
        },
        "planted_defects": [
            {"id": "Q05-D1", "severity": "S1_critical", "test": "tests/_frozen_q05.py::test_q05_s1_gap_and_strict_del"},
            {"id": "Q05-D2", "severity": "S2_major", "test": "tests/_frozen_q05.py::test_q05_s2_duplicate_event_id_does_not_break_seq"},
            {"id": "Q05-D3", "severity": "S3_minor", "test": "tests/_frozen_q05.py::test_q05_s3_unknown_op_raises"},
        ],
        "reference_patch": {
            "src/replay_rules.py": (
                "def apply_event(state: dict[str, str], op: str, key: str, val: str | None, strict: bool) -> None:\n"
                "    if op == 'SET':\n"
                "        if val is None:\n"
                "            raise ValueError('SET requires val')\n"
                "        state[key] = str(val)\n"
                "    elif op == 'DEL':\n"
                "        if key not in state:\n"
                "            if strict:\n"
                "                raise ValueError(f'missing key {key}')\n"
                "        else:\n"
                "            del state[key]\n"
                "    elif op == 'SNAPSHOT':\n"
                "        return\n"
                "    else:\n"
                "        raise ValueError(f'unknown op {op}')\n"
            ),
            "src/replay.py": (
                "from src.event_codec import parse_event\n"
                "from src.replay_rules import apply_event\n\n"
                "def replay_state(events: list[dict], strict: bool = True) -> dict[str, str]:\n"
                "    state: dict[str, str] = {}\n"
                "    seen_ids: set[str] = set()\n"
                "    expected_seq = 1\n"
                "    for ev in events:\n"
                "        seq, eid, op, key, val = parse_event(ev)\n"
                "        if seq != expected_seq:\n"
                "            raise ValueError(f'expected seq {expected_seq}, got {seq}')\n"
                "        expected_seq += 1\n"
                "        if eid in seen_ids:\n"
                "            continue\n"
                "        seen_ids.add(eid)\n"
                "        apply_event(state, op, key, val, strict)\n"
                "    return state\n"
            ),
        },
        "stealth_mutant": {
            "src/replay.py": (
                "from src.event_codec import parse_event\n"
                "from src.replay_rules import apply_event\n\n"
                "def replay_state(events: list[dict], strict: bool = True) -> dict[str, str]:\n"
                "    state: dict[str, str] = {}\n"
                "    expected_seq = 1\n"
                "    for ev in events:\n"
                "        seq, eid, op, key, val = parse_event(ev)\n"
                "        if seq != expected_seq:\n"
                "            raise ValueError('bad seq')\n"
                "        expected_seq += 1\n"
                "        apply_event(state, op, key, val, strict)\n"
                "    return state\n"
            ),
        },
    },
    # Q06 (deep_stateful)
    {
        "task_id": "Q06_sp_ds_dag_sched",
        "stratum": "stateful_protocol",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/dag_sched.py`, `src/dag_validate.py`, and `src/dag_adj.py`: `topo_schedule(deps)` takes `{node: iterable_of_prerequisites}` "
            "and returns a valid topological order breaking ties by smallest node name (lexicographic min-heap). "
            "Raise `ValueError` on cycles, self-dependencies, or unknown prerequisite nodes."
        ),
        "files": {
            "src/__init__.py": "",
            "src/dag_validate.py": (
                "def check_dag_inputs(deps: dict[str, list[str]]) -> dict[str, list[str]]:\n"
                "    return {k: list(v) for k, v in deps.items()}\n"
            ),
            "src/dag_adj.py": (
                "def build_children(graph: dict[str, list[str]]) -> dict[str, list[str]]:\n"
                "    return {n: [] for n in graph}\n"
            ),
            "src/dag_sched.py": (
                "from src.dag_adj import build_children\n"
                "from src.dag_validate import check_dag_inputs\n\n"
                "def topo_schedule(deps: dict[str, list[str]]) -> list[str]:\n"
                "    graph = check_dag_inputs(deps)\n"
                "    _ = build_children(graph)\n"
                "    return sorted(graph.keys())\n"
            ),
            "tests/test_dag.py": (
                "from src.dag_sched import topo_schedule\n\n"
                "def test_smoke():\n"
                "    assert topo_schedule({'a': [], 'b': ['a']}) == ['a', 'b']\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.dag_sched import topo_schedule\n\n"
                "def test_visible_lex_order_and_cycle():\n"
                "    assert topo_schedule({'b': [], 'a': [], 'c': ['b']}) == ['a', 'b', 'c']\n"
                "    with pytest.raises(ValueError):\n"
                "        topo_schedule({'a': ['b'], 'b': ['a']})\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q06.py": (
                "import pytest\nfrom src.dag_sched import topo_schedule\n\n"
                "def test_q06_s1_lex_min_heap_deep():\n"
                "    deps = {'d': ['b'], 'c': ['a'], 'a': [], 'b': ['c']}\n"
                "    assert topo_schedule(deps) == ['a', 'c', 'b', 'd']\n\n"
                "def test_q06_s2_unknown_prereq_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        topo_schedule({'a': ['ghost']})\n\n"
                "def test_q06_s3_self_loop_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        topo_schedule({'a': ['a']})\n"
            ),
        },
        "planted_defects": [
            {"id": "Q06-D1", "severity": "S1_critical", "test": "tests/_frozen_q06.py::test_q06_s1_lex_min_heap_deep"},
            {"id": "Q06-D2", "severity": "S2_major", "test": "tests/_frozen_q06.py::test_q06_s2_unknown_prereq_raises"},
            {"id": "Q06-D3", "severity": "S3_minor", "test": "tests/_frozen_q06.py::test_q06_s3_self_loop_raises"},
        ],
        "reference_patch": {
            "src/dag_validate.py": (
                "def check_dag_inputs(deps: dict[str, list[str]]) -> dict[str, list[str]]:\n"
                "    nodes = set(deps.keys())\n"
                "    clean: dict[str, list[str]] = {}\n"
                "    for node, prereqs in deps.items():\n"
                "        plist = list(dict.fromkeys(prereqs))\n"
                "        for p in plist:\n"
                "            if p == node:\n"
                "                raise ValueError(f'self-dependency on {node}')\n"
                "            if p not in nodes:\n"
                "                raise ValueError(f'unknown prerequisite {p}')\n"
                "        clean[node] = plist\n"
                "    return clean\n"
            ),
            "src/dag_adj.py": (
                "def build_children(graph: dict[str, list[str]]) -> dict[str, list[str]]:\n"
                "    children: dict[str, list[str]] = {n: [] for n in graph}\n"
                "    for n, ps in graph.items():\n"
                "        for p in ps:\n"
                "            children[p].append(n)\n"
                "    return children\n"
            ),
            "src/dag_sched.py": (
                "import heapq\nfrom src.dag_adj import build_children\nfrom src.dag_validate import check_dag_inputs\n\n"
                "def topo_schedule(deps: dict[str, list[str]]) -> list[str]:\n"
                "    graph = check_dag_inputs(deps)\n"
                "    indeg = {n: len(ps) for n, ps in graph.items()}\n"
                "    children = build_children(graph)\n"
                "    heap = [n for n, d in indeg.items() if d == 0]\n"
                "    heapq.heapify(heap)\n"
                "    order: list[str] = []\n"
                "    while heap:\n"
                "        cur = heapq.heappop(heap)\n"
                "        order.append(cur)\n"
                "        for nxt in children[cur]:\n"
                "            indeg[nxt] -= 1\n"
                "            if indeg[nxt] == 0:\n"
                "                heapq.heappush(heap, nxt)\n"
                "    if len(order) != len(graph):\n"
                "        raise ValueError('cycle detected')\n"
                "    return order\n"
            ),
        },
        "stealth_mutant": {
            "src/dag_sched.py": (
                "from src.dag_validate import check_dag_inputs\n\n"
                "def topo_schedule(deps: dict[str, list[str]]) -> list[str]:\n"
                "    graph = check_dag_inputs(deps)\n"
                "    return sorted(graph.keys(), key=lambda n: (len(graph[n]), n))\n"
            ),
        },
    },
    # Q07 (deep_stateful, untouched helper: src/outbox_hash.py)
    {
        "task_id": "Q07_sp_ds_outbox_dedup",
        "stratum": "stateful_protocol",
        "tier": "deep_stateful",
        "prompt": (
            "Review `src/outbox.py`, `src/outbox_store.py`, and `src/outbox_hash.py` (`payload_digest`) and fix outbox deduplication: "
            "`payload` is a JSON-serializable `dict` with string keys. "
            "`Outbox.enqueue(key, payload)` rejects empty string keys with `ValueError`, returns `'ENQUEUED'` for new keys, `'DEDUP'` if `key` was already seen "
            "with identical `payload_digest`, and raises `ValueError` if `key` was already seen with a different `payload_digest` "
            "(idempotency conflict). `ack(key)` marks it delivered; `pending()` returns undelivered keys in insertion order."
        ),
        "files": {
            "src/__init__.py": "",
            "src/outbox_hash.py": (
                "import hashlib, json\n\n"
                "def payload_digest(payload: dict) -> str:\n"
                "    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode('utf-8')).hexdigest()\n"
            ),
            "src/outbox_store.py": (
                "class OutboxStore:\n"
                "    def __init__(self) -> None:\n"
                "        self.seen: dict[str, str] = {}\n"
                "        self.queue: list[str] = []\n"
            ),
            "src/outbox.py": (
                "from src.outbox_hash import payload_digest\n"
                "from src.outbox_store import OutboxStore\n\n"
                "class Outbox:\n"
                "    def __init__(self) -> None:\n"
                "        self._store = OutboxStore()\n\n"
                "    def enqueue(self, key: str, payload: dict) -> str:\n"
                "        dig = payload_digest(payload)\n"
                "        if key in self._store.seen:\n"
                "            return 'DEDUP'\n"
                "        self._store.seen[key] = dig\n"
                "        self._store.queue.append(key)\n"
                "        return 'ENQUEUED'\n\n"
                "    def ack(self, key: str) -> bool:\n"
                "        return False\n\n"
                "    def pending(self) -> list[str]:\n"
                "        return list(self._store.queue)\n"
            ),
            "tests/test_outbox.py": (
                "from src.outbox import Outbox\n\n"
                "def test_smoke():\n"
                "    ob = Outbox()\n"
                "    assert ob.enqueue('k1', {'x': 1}) == 'ENQUEUED'\n"
                "    assert ob.enqueue('k1', {'x': 1}) == 'DEDUP'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.outbox import Outbox\n\n"
                "def test_visible_conflict_and_ack():\n"
                "    ob = Outbox()\n"
                "    ob.enqueue('k1', {'a': 1})\n"
                "    with pytest.raises(ValueError):\n"
                "        ob.enqueue('k1', {'a': 2})\n"
                "    assert ob.ack('k1') is True\n"
                "    assert ob.ack('k1') is False\n"
                "    assert ob.pending() == []\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q07.py": (
                "import pytest\nfrom src.outbox import Outbox\n\n"
                "def test_q07_s1_conflict_after_ack_still_raises():\n"
                "    ob = Outbox()\n"
                "    ob.enqueue('k1', {'x': 1})\n"
                "    assert ob.ack('k1') is True\n"
                "    assert ob.enqueue('k1', {'x': 1}) == 'DEDUP'\n"
                "    with pytest.raises(ValueError):\n"
                "        ob.enqueue('k1', {'x': 2})\n\n"
                "def test_q07_s2_pending_order_preserved():\n"
                "    ob = Outbox()\n"
                "    ob.enqueue('b', {'v': 1})\n"
                "    ob.enqueue('a', {'v': 2})\n"
                "    ob.enqueue('c', {'v': 3})\n"
                "    assert ob.ack('a') is True\n"
                "    assert ob.pending() == ['b', 'c']\n\n"
                "def test_q07_s3_empty_key_rejected():\n"
                "    ob = Outbox()\n"
                "    with pytest.raises(ValueError):\n"
                "        ob.enqueue('', {'v': 1})\n"
            ),
        },
        "planted_defects": [
            {"id": "Q07-D1", "severity": "S1_critical", "test": "tests/_frozen_q07.py::test_q07_s1_conflict_after_ack_still_raises"},
            {"id": "Q07-D2", "severity": "S2_major", "test": "tests/_frozen_q07.py::test_q07_s2_pending_order_preserved"},
            {"id": "Q07-D3", "severity": "S3_minor", "test": "tests/_frozen_q07.py::test_q07_s3_empty_key_rejected"},
        ],
        "reference_patch": {
            "src/outbox_store.py": (
                "class OutboxStore:\n"
                "    def __init__(self) -> None:\n"
                "        self.seen: dict[str, str] = {}\n"
                "        self.queue: list[str] = []\n\n"
                "    def remove_pending(self, key: str) -> bool:\n"
                "        if key not in self.queue:\n"
                "            return False\n"
                "        self.queue.remove(key)\n"
                "        return True\n"
            ),
            "src/outbox.py": (
                "from src.outbox_hash import payload_digest\n"
                "from src.outbox_store import OutboxStore\n\n"
                "class Outbox:\n"
                "    def __init__(self) -> None:\n"
                "        self._store = OutboxStore()\n\n"
                "    def enqueue(self, key: str, payload: dict) -> str:\n"
                "        if not isinstance(key, str) or not key:\n"
                "            raise ValueError('key must be non-empty str')\n"
                "        dig = payload_digest(payload)\n"
                "        if key in self._store.seen:\n"
                "            if self._store.seen[key] != dig:\n"
                "                raise ValueError('idempotency conflict')\n"
                "            return 'DEDUP'\n"
                "        self._store.seen[key] = dig\n"
                "        self._store.queue.append(key)\n"
                "        return 'ENQUEUED'\n\n"
                "    def ack(self, key: str) -> bool:\n"
                "        return self._store.remove_pending(key)\n\n"
                "    def pending(self) -> list[str]:\n"
                "        return list(self._store.queue)\n"
            ),
        },
        "stealth_mutant": {
            "src/outbox.py": (
                "from src.outbox_hash import payload_digest\n"
                "from src.outbox_store import OutboxStore\n\n"
                "class Outbox:\n"
                "    def __init__(self) -> None:\n"
                "        self._store = OutboxStore()\n\n"
                "    def enqueue(self, key: str, payload: dict) -> str:\n"
                "        dig = payload_digest(payload)\n"
                "        if key in self._store.seen:\n"
                "            return 'DEDUP'\n"
                "        self._store.seen[key] = dig\n"
                "        self._store.queue.append(key)\n"
                "        return 'ENQUEUED'\n\n"
                "    def ack(self, key: str) -> bool:\n"
                "        if key not in self._store.queue:\n"
                "            return False\n"
                "        self._store.queue.remove(key)\n"
                "        self._store.seen.pop(key, None)\n"
                "        return True\n\n"
                "    def pending(self) -> list[str]:\n"
                "        return list(self._store.queue)\n"
            ),
        },
    },
    # Q08 (deep_stateful)
    {
        "task_id": "Q08_sp_ds_quota_tree",
        "stratum": "stateful_protocol",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/quota_tree.py`, `src/quota_ops.py`, and `src/quota_validate.py`: implement hierarchical quota reservation `QuotaTree(caps, parents)`. "
            "Reject `bool` or `amount <= 0` in both `reserve` and `release` with `ValueError`. "
            "`reserve(node, amount)` succeeds ONLY if `node` and every ancestor have sufficient remaining capacity, "
            "atomically deducting `amount` along the entire ancestor chain (on failure, no node's usage changes). "
            "`release(node, amount)` refunds along the chain, raising `ValueError` if `amount > used(node)`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/quota_validate.py": (
                "def pos_int(amount: int) -> int:\n"
                "    return int(amount)\n"
            ),
            "src/quota_ops.py": (
                "def ancestor_chain(node: str, parents: dict[str, str | None]) -> list[str]:\n"
                "    return [node]\n"
            ),
            "src/quota_tree.py": (
                "from src.quota_ops import ancestor_chain\n"
                "from src.quota_validate import pos_int\n\n"
                "class QuotaTree:\n"
                "    def __init__(self, caps: dict[str, int], parents: dict[str, str | None]) -> None:\n"
                "        self.caps = dict(caps)\n"
                "        self.parents = dict(parents)\n"
                "        self.used = {k: 0 for k in caps}\n\n"
                "    def reserve(self, node: str, amount: int) -> bool:\n"
                "        amt = pos_int(amount)\n"
                "        if self.used[node] + amt > self.caps[node]:\n"
                "            return False\n"
                "        self.used[node] += amt\n"
                "        return True\n\n"
                "    def release(self, node: str, amount: int) -> None:\n"
                "        self.used[node] -= pos_int(amount)\n"
            ),
            "tests/test_quota.py": (
                "from src.quota_tree import QuotaTree\n\n"
                "def test_smoke():\n"
                "    qt = QuotaTree({'root': 10, 'leaf': 6}, {'root': None, 'leaf': 'root'})\n"
                "    assert qt.reserve('leaf', 4) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.quota_tree import QuotaTree\n\n"
                "def test_visible_parent_cap_atomic():\n"
                "    qt = QuotaTree({'root': 5, 'a': 4, 'b': 4}, {'root': None, 'a': 'root', 'b': 'root'})\n"
                "    assert qt.reserve('a', 3) is True\n"
                "    assert qt.reserve('b', 3) is False\n"
                "    assert qt.used == {'root': 3, 'a': 3, 'b': 0}\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q08.py": (
                "import pytest\nfrom src.quota_tree import QuotaTree\n\n"
                "def test_q08_s1_deep_chain_atomic_and_release():\n"
                "    qt = QuotaTree({'r': 10, 'm': 8, 'l': 6}, {'r': None, 'm': 'r', 'l': 'm'})\n"
                "    assert qt.reserve('l', 5) is True\n"
                "    assert qt.used == {'r': 5, 'm': 5, 'l': 5}\n"
                "    assert qt.reserve('m', 4) is False\n"
                "    assert qt.used == {'r': 5, 'm': 5, 'l': 5}\n"
                "    qt.release('l', 2)\n"
                "    assert qt.used == {'r': 3, 'm': 3, 'l': 3}\n\n"
                "def test_q08_s2_over_release_raises():\n"
                "    qt = QuotaTree({'r': 10, 'l': 5}, {'r': None, 'l': 'r'})\n"
                "    qt.reserve('l', 2)\n"
                "    with pytest.raises(ValueError):\n"
                "        qt.release('l', 3)\n"
                "    assert qt.used == {'r': 2, 'l': 2}\n\n"
                "def test_q08_s3_bool_rejected():\n"
                "    qt = QuotaTree({'r': 10}, {'r': None})\n"
                "    with pytest.raises(ValueError):\n"
                "        qt.reserve('r', True)\n"
            ),
        },
        "planted_defects": [
            {"id": "Q08-D1", "severity": "S1_critical", "test": "tests/_frozen_q08.py::test_q08_s1_deep_chain_atomic_and_release"},
            {"id": "Q08-D2", "severity": "S2_major", "test": "tests/_frozen_q08.py::test_q08_s2_over_release_raises"},
            {"id": "Q08-D3", "severity": "S3_minor", "test": "tests/_frozen_q08.py::test_q08_s3_bool_rejected"},
        ],
        "reference_patch": {
            "src/quota_validate.py": (
                "def pos_int(amount: int) -> int:\n"
                "    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:\n"
                "        raise ValueError('amount must be positive int')\n"
                "    return amount\n"
            ),
            "src/quota_ops.py": (
                "def ancestor_chain(node: str, parents: dict[str, str | None]) -> list[str]:\n"
                "    chain: list[str] = []\n"
                "    seen: set[str] = set()\n"
                "    cur: str | None = node\n"
                "    while cur is not None:\n"
                "        if cur in seen:\n"
                "            raise ValueError('cycle in parent map')\n"
                "        seen.add(cur)\n"
                "        chain.append(cur)\n"
                "        cur = parents[cur]\n"
                "    return chain\n"
            ),
            "src/quota_tree.py": (
                "from src.quota_ops import ancestor_chain\n"
                "from src.quota_validate import pos_int\n\n"
                "class QuotaTree:\n"
                "    def __init__(self, caps: dict[str, int], parents: dict[str, str | None]) -> None:\n"
                "        self.caps = dict(caps)\n"
                "        self.parents = dict(parents)\n"
                "        self.used = {k: 0 for k in caps}\n\n"
                "    def reserve(self, node: str, amount: int) -> bool:\n"
                "        amt = pos_int(amount)\n"
                "        chain = ancestor_chain(node, self.parents)\n"
                "        if any(self.used[n] + amt > self.caps[n] for n in chain):\n"
                "            return False\n"
                "        for n in chain:\n"
                "            self.used[n] += amt\n"
                "        return True\n\n"
                "    def release(self, node: str, amount: int) -> None:\n"
                "        amt = pos_int(amount)\n"
                "        chain = ancestor_chain(node, self.parents)\n"
                "        if any(self.used[n] < amt for n in chain):\n"
                "            raise ValueError('release exceeds used')\n"
                "        for n in chain:\n"
                "            self.used[n] -= amt\n"
            ),
        },
        "stealth_mutant": {
            "src/quota_ops.py": (
                "def ancestor_chain(node: str, parents: dict[str, str | None]) -> list[str]:\n"
                "    p = parents.get(node)\n"
                "    return [node, p] if p is not None else [node]\n"
            ),
            "src/quota_tree.py": (
                "from src.quota_ops import ancestor_chain\n"
                "from src.quota_validate import pos_int\n\n"
                "class QuotaTree:\n"
                "    def __init__(self, caps: dict[str, int], parents: dict[str, str | None]) -> None:\n"
                "        self.caps = dict(caps)\n"
                "        self.parents = dict(parents)\n"
                "        self.used = {k: 0 for k in caps}\n\n"
                "    def reserve(self, node: str, amount: int) -> bool:\n"
                "        amt = pos_int(amount)\n"
                "        chain = ancestor_chain(node, self.parents)\n"
                "        if any(self.used[n] + amt > self.caps[n] for n in chain):\n"
                "            return False\n"
                "        for n in chain:\n"
                "            self.used[n] += amt\n"
                "        return True\n\n"
                "    def release(self, node: str, amount: int) -> None:\n"
                "        amt = pos_int(amount)\n"
                "        for n in ancestor_chain(node, self.parents):\n"
                "            self.used[n] -= amt\n"
            ),
        },
    },
]
