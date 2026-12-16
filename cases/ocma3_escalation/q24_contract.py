"""OCMA-3 Q17-Q24: contract_parser_sync tasks (4 multi_coupled, 4 deep_stateful)."""
from __future__ import annotations

CONTRACT_TASKS: list[dict] = [
    # Q17 (multi_coupled, untouched helper: src/sv_parse.py)
    {
        "task_id": "Q17_cp_mc_semver_expr",
        "stratum": "contract_parser_sync",
        "tier": "multi_coupled",
        "prompt": (
            "Review `src/sv_match.py` and `src/sv_parse.py` (`parse_ver`) and fix semver matching: "
            "`matches_expr(ver_str, expr)` must support comma-separated comparators (`>=1.2.0,<2.0.0`, `==1.2.3`, `!=1.5.0`, `~1.2.0` "
            "meaning `>=1.2.0,<1.3.0`, `^1.2.3` meaning `>=1.2.3,<2.0.0`, `^0.2.3` meaning `>=0.2.3,<0.3.0`, and `^0.0.3` meaning `>=0.0.3,<0.0.4`), "
            "raising `ValueError` on empty or malformed clauses."
        ),
        "files": {
            "src/__init__.py": "",
            "src/sv_parse.py": (
                "import re\n\n"
                "def parse_ver(s: str) -> tuple[int, int, int]:\n"
                "    m = re.fullmatch(r'(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)', s.strip())\n"
                "    if not m:\n"
                "        raise ValueError(f'invalid semver: {s!r}')\n"
                "    return int(m.group(1)), int(m.group(2)), int(m.group(3))\n"
            ),
            "src/sv_match.py": (
                "from src.sv_parse import parse_ver\n\n"
                "def matches_expr(ver_str: str, expr: str) -> bool:\n"
                "    return parse_ver(ver_str) == parse_ver(expr.lstrip('=><~^!'))\n"
            ),
            "tests/test_sv_match.py": (
                "from src.sv_match import matches_expr\n\n"
                "def test_smoke():\n"
                "    assert matches_expr('1.2.3', '==1.2.3') is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.sv_match import matches_expr\n\n"
                "def test_visible_range_and_tilde():\n"
                "    assert matches_expr('1.2.5', '>=1.2.0,<1.3.0') is True\n"
                "    assert matches_expr('1.3.0', '~1.2.0') is False\n"
                "    with pytest.raises(ValueError):\n"
                "        matches_expr('1.0.0', '')\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q17.py": (
                "import pytest\nfrom src.sv_match import matches_expr\n\n"
                "def test_q17_s1_caret_zero_major_and_multi_clause():\n"
                "    assert matches_expr('0.2.9', '^0.2.3') is True\n"
                "    assert matches_expr('0.3.0', '^0.2.3') is False\n"
                "    assert matches_expr('1.5.0', '^1.2.3,!=1.5.0') is False\n\n"
                "def test_q17_s2_caret_zero_zero_patch():\n"
                "    assert matches_expr('0.0.3', '^0.0.3') is True\n"
                "    assert matches_expr('0.0.4', '^0.0.3') is False\n\n"
                "def test_q17_s3_bad_operator_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        matches_expr('1.0.0', '>>1.0.0')\n"
            ),
        },
        "planted_defects": [
            {"id": "Q17-D1", "severity": "S1_critical", "test": "tests/_frozen_q17.py::test_q17_s1_caret_zero_major_and_multi_clause"},
            {"id": "Q17-D2", "severity": "S2_major", "test": "tests/_frozen_q17.py::test_q17_s2_caret_zero_zero_patch"},
            {"id": "Q17-D3", "severity": "S3_minor", "test": "tests/_frozen_q17.py::test_q17_s3_bad_operator_raises"},
        ],
        "reference_patch": {
            "src/sv_match.py": (
                "from src.sv_parse import parse_ver\n\n"
                "def _match_one(v: tuple[int, int, int], clause: str) -> bool:\n"
                "    c = clause.strip()\n"
                "    if not c:\n"
                "        raise ValueError('empty clause')\n"
                "    for op in ('>=', '<=', '==', '!=', '>', '<', '~', '^'):\n"
                "        if c.startswith(op):\n"
                "            tgt = parse_ver(c[len(op):])\n"
                "            if op == '>=': return v >= tgt\n"
                "            if op == '<=': return v <= tgt\n"
                "            if op == '==': return v == tgt\n"
                "            if op == '!=': return v != tgt\n"
                "            if op == '>': return v > tgt\n"
                "            if op == '<': return v < tgt\n"
                "            if op == '~': return tgt <= v < (tgt[0], tgt[1] + 1, 0)\n"
                "            if op == '^':\n"
                "                if tgt[0] > 0:\n"
                "                    hi = (tgt[0] + 1, 0, 0)\n"
                "                elif tgt[1] > 0:\n"
                "                    hi = (0, tgt[1] + 1, 0)\n"
                "                else:\n"
                "                    hi = (0, 0, tgt[2] + 1)\n"
                "                return tgt <= v < hi\n"
                "    raise ValueError(f'unsupported clause: {clause!r}')\n\n"
                "def matches_expr(ver_str: str, expr: str) -> bool:\n"
                "    if not expr or not expr.strip():\n"
                "        raise ValueError('empty expr')\n"
                "    v = parse_ver(ver_str)\n"
                "    return all(_match_one(v, part) for part in expr.split(','))\n"
            ),
        },
        "stealth_mutant": {
            "src/sv_match.py": (
                "from src.sv_parse import parse_ver\n\n"
                "def _match_one(v: tuple[int, int, int], clause: str) -> bool:\n"
                "    c = clause.strip()\n"
                "    for op in ('>=', '<=', '==', '!=', '>', '<', '~', '^'):\n"
                "        if c.startswith(op):\n"
                "            tgt = parse_ver(c[len(op):])\n"
                "            if op == '>=': return v >= tgt\n"
                "            if op == '<=': return v <= tgt\n"
                "            if op == '==': return v == tgt\n"
                "            if op == '!=': return v != tgt\n"
                "            if op == '>': return v > tgt\n"
                "            if op == '<': return v < tgt\n"
                "            if op == '~': return tgt <= v < (tgt[0], tgt[1] + 1, 0)\n"
                "            if op == '^': return tgt <= v < (tgt[0] + 1, 0, 0)\n"
                "    raise ValueError('bad')\n\n"
                "def matches_expr(ver_str: str, expr: str) -> bool:\n"
                "    if not expr.strip():\n"
                "        raise ValueError('empty')\n"
                "    v = parse_ver(ver_str)\n"
                "    return all(_match_one(v, part) for part in expr.split(','))\n"
            ),
        },
    },
    # Q18 (multi_coupled - fresh HTTP Accept media-range negotiation)
    {
        "task_id": "Q18_cp_mc_media_neg",
        "stratum": "contract_parser_sync",
        "tier": "multi_coupled",
        "prompt": (
            "Fix `src/media_select.py` and `src/media_parse.py`: `parse_accept(header)` parses comma-separated HTTP `Accept` media ranges "
            "`type/subtype;q=weight` (default `q=1.0`; reject `q < 0`, `q > 1`, non-numeric `q`, or missing `/` with `ValueError`). "
            "`negotiate(accept_header, offers)` determines each offer's effective `q` from its most specific matching range "
            "(`type/subtype > type/* > */*`, breaking same-specificity range ties by highest `q`), excludes offers with effective `q == 0.0`, "
            "and returns the matching offer with the highest effective `q` (breaking ties by earliest index in `offers`), or `None` if no offer matches."
        ),
        "files": {
            "src/__init__.py": "",
            "src/media_parse.py": (
                "def parse_accept(header: str) -> list[tuple[str, str, float]]:\n"
                "    return [('*', '*', 1.0)]\n"
            ),
            "src/media_select.py": (
                "from src.media_parse import parse_accept\n\n"
                "def negotiate(accept_header: str, offers: list[str]) -> str | None:\n"
                "    _ = parse_accept(accept_header)\n"
                "    return offers[0] if offers else None\n"
            ),
            "tests/test_media.py": (
                "from src.media_select import negotiate\n\n"
                "def test_smoke():\n"
                "    assert negotiate('application/json', ['application/json', 'text/plain']) == 'application/json'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.media_select import negotiate\n\n"
                "def test_visible_q_and_bad_q():\n"
                "    assert negotiate('text/plain;q=0.5, application/json;q=0.9', ['text/plain', 'application/json']) == 'application/json'\n"
                "    with pytest.raises(ValueError):\n"
                "        negotiate('text/plain;q=1.5', ['text/plain'])\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q18.py": (
                "import pytest\nfrom src.media_select import negotiate\n\n"
                "def test_q18_s1_specificity_and_q_zero_exclusion():\n"
                "    assert negotiate('text/*;q=0.9, text/html;q=0.5, */*;q=1.0', ['application/json', 'text/html']) == 'application/json'\n"
                "    assert negotiate('text/html;q=0, text/*;q=0.8', ['text/html', 'text/plain']) == 'text/plain'\n\n"
                "def test_q18_s2_offer_order_tie_break():\n"
                "    assert negotiate('text/*;q=0.8', ['text/plain', 'text/html']) == 'text/plain'\n\n"
                "def test_q18_s3_missing_slash_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        negotiate('invalidrange', ['text/plain'])\n"
            ),
        },
        "planted_defects": [
            {"id": "Q18-D1", "severity": "S1_critical", "test": "tests/_frozen_q18.py::test_q18_s1_specificity_and_q_zero_exclusion"},
            {"id": "Q18-D2", "severity": "S2_major", "test": "tests/_frozen_q18.py::test_q18_s2_offer_order_tie_break"},
            {"id": "Q18-D3", "severity": "S3_minor", "test": "tests/_frozen_q18.py::test_q18_s3_missing_slash_raises"},
        ],
        "reference_patch": {
            "src/media_parse.py": (
                "import math\n\n"
                "def parse_accept(header: str) -> list[tuple[str, str, float]]:\n"
                "    if not header or not header.strip():\n"
                "        raise ValueError('empty Accept header')\n"
                "    out: list[tuple[str, str, float]] = []\n"
                "    for part in header.split(','):\n"
                "        segs = [s.strip() for s in part.strip().split(';') if s.strip()]\n"
                "        if not segs or '/' not in segs[0]:\n"
                "            raise ValueError(f'bad media range: {part!r}')\n"
                "        mtype, msub = (x.strip().lower() for x in segs[0].split('/', 1))\n"
                "        if not mtype or not msub:\n"
                "            raise ValueError(f'bad media range: {part!r}')\n"
                "        q = 1.0\n"
                "        for param in segs[1:]:\n"
                "            if param.startswith('q='):\n"
                "                try:\n"
                "                    q = float(param[2:])\n"
                "                except ValueError as exc:\n"
                "                    raise ValueError('invalid q') from exc\n"
                "                if not math.isfinite(q) or q < 0.0 or q > 1.0:\n"
                "                    raise ValueError('q out of range')\n"
                "        out.append((mtype, msub, q))\n"
                "    return out\n"
            ),
            "src/media_select.py": (
                "from src.media_parse import parse_accept\n\n"
                "def negotiate(accept_header: str, offers: list[str]) -> str | None:\n"
                "    ranges = parse_accept(accept_header)\n"
                "    best_score: tuple[float, int] | None = None\n"
                "    best_offer: str | None = None\n"
                "    for idx, offer in enumerate(offers):\n"
                "        otype, osub = (x.strip().lower() for x in offer.split('/', 1))\n"
                "        matched: list[tuple[int, float]] = []\n"
                "        for rt, rs, q in ranges:\n"
                "            if rt == otype and rs == osub:\n"
                "                matched.append((2, q))\n"
                "            elif rt == otype and rs == '*':\n"
                "                matched.append((1, q))\n"
                "            elif rt == '*' and rs == '*':\n"
                "                matched.append((0, q))\n"
                "        if not matched:\n"
                "            continue\n"
                "        matched.sort(key=lambda item: (item[0], item[1]), reverse=True)\n"
                "        q_eff = matched[0][1]\n"
                "        if q_eff <= 0.0:\n"
                "            continue\n"
                "        score = (q_eff, -idx)\n"
                "        if best_score is None or score > best_score:\n"
                "            best_score = score\n"
                "            best_offer = offer\n"
                "    return best_offer\n"
            ),
        },
        "stealth_mutant": {
            "src/media_parse.py": (
                "def parse_accept(header: str) -> list[tuple[str, str, float]]:\n"
                "    out: list[tuple[str, str, float]] = []\n"
                "    for part in header.split(','):\n"
                "        segs = [s.strip() for s in part.split(';')]\n"
                "        if '/' not in segs[0]:\n"
                "            raise ValueError('bad range')\n"
                "        t, s = segs[0].split('/', 1)\n"
                "        q = 1.0\n"
                "        for p in segs[1:]:\n"
                "            if p.startswith('q='):\n"
                "                q = float(p[2:])\n"
                "                if q < 0.0 or q > 1.0:\n"
                "                    raise ValueError('bad q')\n"
                "        out.append((t, s, q))\n"
                "    return out\n"
            ),
            "src/media_select.py": (
                "from src.media_parse import parse_accept\n\n"
                "def negotiate(accept_header: str, offers: list[str]) -> str | None:\n"
                "    ranges = parse_accept(accept_header)\n"
                "    best_q = 0.0\n"
                "    best_offer = None\n"
                "    for offer in offers:\n"
                "        ot, os = offer.split('/', 1)\n"
                "        for rt, rs, q in ranges:\n"
                "            if (rt == '*' or rt == ot) and (rs == '*' or rs == os) and q > best_q:\n"
                "                best_q = q\n"
                "                best_offer = offer\n"
                "    return best_offer\n"
            ),
        },
    },
    # Q19 (multi_coupled, untouched helper: src/path_rules.py)
    {
        "task_id": "Q19_cp_mc_sandbox_path",
        "stratum": "contract_parser_sync",
        "tier": "multi_coupled",
        "prompt": (
            "Review `src/sandbox_path.py` and `src/path_rules.py` (`is_clean_rel`) and fix sandbox path resolution: "
            "`resolve_sandbox_rel(raw)` must convert backslashes (`\\\\`) to forward slashes (`/`), collapse repeated slashes, `.`, and valid `..`, "
            "and reject empty paths, `.`-only results (e.g. `a/..`), absolute paths, drive prefixes (`C:`), NUL bytes, or any `..` escaping root (`../x`, `a/../../b`) with `ValueError`."
        ),
        "files": {
            "src/__init__.py": "",
            "src/path_rules.py": (
                "def is_clean_rel(rel: str) -> bool:\n"
                "    if not rel or rel.startswith('/') or '..' in rel.split('/'):\n"
                "        return False\n"
                "    return True\n"
            ),
            "src/sandbox_path.py": (
                "from src.path_rules import is_clean_rel\n\n"
                "def resolve_sandbox_rel(raw: str) -> str:\n"
                "    rel = raw.strip('/')\n"
                "    if not is_clean_rel(rel):\n"
                "        raise ValueError('bad path')\n"
                "    return rel\n"
            ),
            "tests/test_sandbox_path.py": (
                "from src.sandbox_path import resolve_sandbox_rel\n\n"
                "def test_smoke():\n"
                "    assert resolve_sandbox_rel('src/a.py') == 'src/a.py'\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.sandbox_path import resolve_sandbox_rel\n\n"
                "def test_visible_collapse_and_escape():\n"
                "    assert resolve_sandbox_rel('a/./b/../c.py') == 'a/c.py'\n"
                "    for bad in ('/etc/passwd', '../x', 'a/../../b'):\n"
                "        with pytest.raises(ValueError):\n"
                "            resolve_sandbox_rel(bad)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q19.py": (
                "import pytest\nfrom src.sandbox_path import resolve_sandbox_rel\n\n"
                "def test_q19_s1_backslash_and_drive_escape_blocked():\n"
                "    assert resolve_sandbox_rel('a\\\\b\\\\c.py') == 'a/b/c.py'\n"
                "    for bad in ('a\\\\..\\\\..\\\\x', 'C' + ':/x', 'C' + ':x', 'a\\x00b'):\n"
                "        with pytest.raises(ValueError):\n"
                "            resolve_sandbox_rel(bad)\n\n"
                "def test_q19_s2_dot_only_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        resolve_sandbox_rel('.')\n"
                "    with pytest.raises(ValueError):\n"
                "        resolve_sandbox_rel('a/..')\n\n"
                "def test_q19_s3_double_slashes_collapsed():\n"
                "    assert resolve_sandbox_rel('a//b///c.py') == 'a/b/c.py'\n"
            ),
        },
        "planted_defects": [
            {"id": "Q19-D1", "severity": "S1_critical", "test": "tests/_frozen_q19.py::test_q19_s1_backslash_and_drive_escape_blocked"},
            {"id": "Q19-D2", "severity": "S2_major", "test": "tests/_frozen_q19.py::test_q19_s2_dot_only_rejected"},
            {"id": "Q19-D3", "severity": "S3_minor", "test": "tests/_frozen_q19.py::test_q19_s3_double_slashes_collapsed"},
        ],
        "reference_patch": {
            "src/sandbox_path.py": (
                "import re\nfrom src.path_rules import is_clean_rel\n\n"
                "def resolve_sandbox_rel(raw: str) -> str:\n"
                "    if not isinstance(raw, str) or not raw or '\\x00' in raw:\n"
                "        raise ValueError('invalid path')\n"
                "    s = raw.replace('\\\\', '/')\n"
                "    if s.startswith('/') or re.match(r'^[A-Za-z]:', s):\n"
                "        raise ValueError('absolute or drive path forbidden')\n"
                "    stack: list[str] = []\n"
                "    for seg in s.split('/'):\n"
                "        if not seg or seg == '.':\n"
                "            continue\n"
                "        if seg == '..':\n"
                "            if not stack:\n"
                "                raise ValueError('path escapes sandbox')\n"
                "            stack.pop()\n"
                "        else:\n"
                "            stack.append(seg)\n"
                "    rel = '/'.join(stack)\n"
                "    if not is_clean_rel(rel):\n"
                "        raise ValueError('empty or unsafe relative path')\n"
                "    return rel\n"
            ),
        },
        "stealth_mutant": {
            "src/sandbox_path.py": (
                "import posixpath\nfrom src.path_rules import is_clean_rel\n\n"
                "def resolve_sandbox_rel(raw: str) -> str:\n"
                "    if not raw or raw.startswith('/'):\n"
                "        raise ValueError('bad')\n"
                "    rel = posixpath.normpath(raw)\n"
                "    if not is_clean_rel(rel) or rel == '.':\n"
                "        raise ValueError('bad')\n"
                "    return rel\n"
            ),
        },
    },
    # Q20 (multi_coupled)
    {
        "task_id": "Q20_cp_mc_hash_chain",
        "stratum": "contract_parser_sync",
        "tier": "multi_coupled",
        "prompt": (
            "Fix `src/chain_verify.py` and `src/chain_hash.py`: `entry_digest(prev_hash, payload)` computes "
            "`sha256(f'{prev_hash}:{canonical_json_payload}')`. `verify_chain(entries, genesis_hash='0'*64)` checks "
            "every entry's `prev` equals prior digest (starting at `genesis_hash`), `hash` equals `entry_digest`, and non-empty chain."
        ),
        "files": {
            "src/__init__.py": "",
            "src/chain_hash.py": (
                "import hashlib, json\n\n"
                "def entry_digest(prev_hash: str, payload: dict) -> str:\n"
                "    return hashlib.sha256(json.dumps(payload).encode('utf-8')).hexdigest()\n"
            ),
            "src/chain_verify.py": (
                "from src.chain_hash import entry_digest\n\n"
                "def verify_chain(entries: list[dict], genesis_hash: str = '0' * 64) -> bool:\n"
                "    return bool(entries) and all('hash' in e for e in entries)\n"
            ),
            "tests/test_chain.py": (
                "from src.chain_hash import entry_digest\nfrom src.chain_verify import verify_chain\n\n"
                "def test_smoke():\n"
                "    g = '0' * 64\n"
                "    h = entry_digest(g, {'a': 1})\n"
                "    assert verify_chain([{'prev': g, 'payload': {'a': 1}, 'hash': h}], g) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.chain_hash import entry_digest\nfrom src.chain_verify import verify_chain\n\n"
                "def test_visible_tamper_and_key_order():\n"
                "    g = '0' * 64\n"
                "    h1 = entry_digest(g, {'b': 2, 'a': 1})\n"
                "    assert h1 == entry_digest(g, {'a': 1, 'b': 2})\n"
                "    assert verify_chain([{'prev': g, 'payload': {'a': 1, 'b': 2}, 'hash': 'bad'}], g) is False\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q20.py": (
                "from src.chain_hash import entry_digest\nfrom src.chain_verify import verify_chain\n\n"
                "def test_q20_s1_prev_link_and_swap_detected():\n"
                "    g = '0' * 64\n"
                "    h1 = entry_digest(g, {'x': 1})\n"
                "    h2 = entry_digest(h1, {'x': 2})\n"
                "    assert verify_chain([\n"
                "        {'prev': g, 'payload': {'x': 1}, 'hash': h1},\n"
                "        {'prev': h1, 'payload': {'x': 2}, 'hash': h2},\n"
                "    ], g) is True\n"
                "    assert verify_chain([\n"
                "        {'prev': g, 'payload': {'x': 1}, 'hash': h1},\n"
                "        {'prev': g, 'payload': {'x': 2}, 'hash': h2},\n"
                "    ], g) is False\n\n"
                "def test_q20_s2_empty_chain_false():\n"
                "    assert verify_chain([]) is False\n\n"
                "def test_q20_s3_missing_fields_false():\n"
                "    assert verify_chain([{'prev': '0' * 64}]) is False\n"
            ),
        },
        "planted_defects": [
            {"id": "Q20-D1", "severity": "S1_critical", "test": "tests/_frozen_q20.py::test_q20_s1_prev_link_and_swap_detected"},
            {"id": "Q20-D2", "severity": "S2_major", "test": "tests/_frozen_q20.py::test_q20_s2_empty_chain_false"},
            {"id": "Q20-D3", "severity": "S3_minor", "test": "tests/_frozen_q20.py::test_q20_s3_missing_fields_false"},
        ],
        "reference_patch": {
            "src/chain_hash.py": (
                "import hashlib, json\n\n"
                "def entry_digest(prev_hash: str, payload: dict) -> str:\n"
                "    body = json.dumps(payload, sort_keys=True, separators=(',', ':'))\n"
                "    return hashlib.sha256(f'{prev_hash}:{body}'.encode('utf-8')).hexdigest()\n"
            ),
            "src/chain_verify.py": (
                "from src.chain_hash import entry_digest\n\n"
                "def verify_chain(entries: list[dict], genesis_hash: str = '0' * 64) -> bool:\n"
                "    if not entries:\n"
                "        return False\n"
                "    expected_prev = genesis_hash\n"
                "    for e in entries:\n"
                "        if not isinstance(e, dict) or not {'prev', 'payload', 'hash'} <= e.keys():\n"
                "            return False\n"
                "        if e['prev'] != expected_prev:\n"
                "            return False\n"
                "        dig = entry_digest(expected_prev, e['payload'])\n"
                "        if e['hash'] != dig:\n"
                "            return False\n"
                "        expected_prev = dig\n"
                "    return True\n"
            ),
        },
        "stealth_mutant": {
            "src/chain_hash.py": (
                "import hashlib, json\n\n"
                "def entry_digest(prev_hash: str, payload: dict) -> str:\n"
                "    body = json.dumps(payload, sort_keys=True, separators=(',', ':'))\n"
                "    return hashlib.sha256(body.encode('utf-8')).hexdigest()\n"
            ),
            "src/chain_verify.py": (
                "from src.chain_hash import entry_digest\n\n"
                "def verify_chain(entries: list[dict], genesis_hash: str = '0' * 64) -> bool:\n"
                "    if not entries:\n"
                "        return False\n"
                "    return all(e.get('hash') == entry_digest(e.get('prev', ''), e.get('payload', {})) for e in entries)\n"
            ),
        },
    },
    # Q21 (deep_stateful)
    {
        "task_id": "Q21_cp_ds_schema_doc_sync",
        "stratum": "contract_parser_sync",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/cfg_sync.py`, `src/cfg_types.py`, `src/cfg_doc.py`, and `docs/schema.md`: `validate_cfg(cfg)` must require `'arm'` (`str`, non-empty, non-whitespace), "
            "`'seed'` (`int`, not `bool`), and `'budget_usd'` (`float`/`int > 0`, not `bool`, checked via `check_budget_usd`), raising `ValueError` otherwise. "
            "`doc_has_keys(doc_text)` checks that `docs/schema.md` documents all three required keys (`arm`, `seed`, `budget_usd`)."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/schema.md": "# Config Schema\nRequired keys: `arm` (non-empty str).\n",
            "src/cfg_doc.py": (
                "def doc_has_keys(doc_text: str) -> bool:\n"
                "    return 'arm' in doc_text\n"
            ),
            "src/cfg_types.py": (
                "def check_budget_usd(bud: object) -> float:\n"
                "    return float(bud)  # type: ignore[arg-type]\n"
            ),
            "src/cfg_sync.py": (
                "from src.cfg_doc import doc_has_keys\n"
                "from src.cfg_types import check_budget_usd\n\n"
                "def validate_cfg(cfg: dict) -> bool:\n"
                "    if not isinstance(cfg, dict) or not cfg.get('arm'):\n"
                "        raise ValueError('invalid cfg')\n"
                "    return True\n"
            ),
            "tests/test_cfg_sync.py": (
                "from src.cfg_sync import validate_cfg\n\n"
                "def test_smoke():\n"
                "    assert validate_cfg({'arm': 'x', 'seed': 0, 'budget_usd': 1.0}) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from pathlib import Path\nimport pytest\nfrom src.cfg_sync import validate_cfg\n\n"
                "def test_visible_cfg_and_doc():\n"
                "    with pytest.raises(ValueError):\n"
                "        validate_cfg({'arm': 'x', 'seed': 0})\n"
                "    doc = Path('docs/schema.md').read_text(encoding='utf-8')\n"
                "    assert 'seed' in doc and 'budget_usd' in doc\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q21.py": (
                "from pathlib import Path\nimport pytest\nfrom src.cfg_sync import validate_cfg\n\n"
                "def test_q21_s1_bool_and_nonpos_budget_rejected():\n"
                "    for bad in (\n"
                "        {'arm': 'x', 'seed': True, 'budget_usd': 1.0},\n"
                "        {'arm': 'x', 'seed': 0, 'budget_usd': True},\n"
                "        {'arm': 'x', 'seed': 0, 'budget_usd': 0.0},\n"
                "    ):\n"
                "        with pytest.raises(ValueError):\n"
                "            validate_cfg(bad)\n\n"
                "def test_q21_s2_doc_lists_all_three():\n"
                "    doc = Path('docs/schema.md').read_text(encoding='utf-8')\n"
                "    for tok in ('arm', 'seed', 'budget_usd'):\n"
                "        assert tok in doc\n\n"
                "def test_q21_s3_whitespace_arm_rejected():\n"
                "    with pytest.raises(ValueError):\n"
                "        validate_cfg({'arm': '   ', 'seed': 0, 'budget_usd': 1.0})\n"
            ),
        },
        "planted_defects": [
            {"id": "Q21-D1", "severity": "S1_critical", "test": "tests/_frozen_q21.py::test_q21_s1_bool_and_nonpos_budget_rejected"},
            {"id": "Q21-D2", "severity": "S2_major", "test": "tests/_frozen_q21.py::test_q21_s2_doc_lists_all_three"},
            {"id": "Q21-D3", "severity": "S3_minor", "test": "tests/_frozen_q21.py::test_q21_s3_whitespace_arm_rejected"},
        ],
        "reference_patch": {
            "docs/schema.md": (
                "# Config Schema\n"
                "Required keys:\n"
                "- `arm`: non-empty `str`\n"
                "- `seed`: `int` (not `bool`)\n"
                "- `budget_usd`: finite positive `int` or `float` (not `bool`)\n"
            ),
            "src/cfg_doc.py": (
                "def doc_has_keys(doc_text: str) -> bool:\n"
                "    return all(k in doc_text for k in ('arm', 'seed', 'budget_usd'))\n"
            ),
            "src/cfg_types.py": (
                "import math\n\n"
                "def check_budget_usd(bud: object) -> float:\n"
                "    if isinstance(bud, bool) or not isinstance(bud, (int, float)) or not math.isfinite(bud) or bud <= 0:\n"
                "        raise ValueError('budget_usd must be > 0')\n"
                "    return float(bud)\n"
            ),
            "src/cfg_sync.py": (
                "from src.cfg_doc import doc_has_keys\n"
                "from src.cfg_types import check_budget_usd\n\n"
                "def validate_cfg(cfg: dict) -> bool:\n"
                "    if not isinstance(cfg, dict):\n"
                "        raise ValueError('cfg must be dict')\n"
                "    arm = cfg.get('arm')\n"
                "    if not isinstance(arm, str) or not arm.strip():\n"
                "        raise ValueError('arm must be non-empty str')\n"
                "    seed = cfg.get('seed')\n"
                "    if isinstance(seed, bool) or not isinstance(seed, int):\n"
                "        raise ValueError('seed must be int')\n"
                "    check_budget_usd(cfg.get('budget_usd'))\n"
                "    return True\n"
            ),
        },
        "stealth_mutant": {
            "docs/schema.md": "# Config Schema\nRequired keys: `arm`, `seed`, `budget_usd`.\n",
            "src/cfg_sync.py": (
                "def validate_cfg(cfg: dict) -> bool:\n"
                "    if not isinstance(cfg, dict) or not {'arm', 'seed', 'budget_usd'} <= cfg.keys():\n"
                "        raise ValueError('missing key')\n"
                "    if not isinstance(cfg['arm'], str) or not cfg['arm']:\n"
                "        raise ValueError('bad arm')\n"
                "    return True\n"
            ),
        },
    },
    # Q22 (deep_stateful, untouched helper: src/filter_lex.py)
    {
        "task_id": "Q22_cp_ds_query_ast",
        "stratum": "contract_parser_sync",
        "tier": "deep_stateful",
        "prompt": (
            "Review `src/filter_eval.py`, `src/filter_ast.py`, and `src/filter_lex.py` (`tokenize`) and fix filter evaluation: "
            "`eval_filter(expr, row)` must parse and evaluate boolean filter expressions with `AND`, `OR`, `NOT`, "
            "parentheses `(...)`, and comparisons `key==val`, `key!=val` (with `NOT` > `AND` > `OR` precedence). "
            "Raise `ValueError` on unbalanced parens or syntax errors."
        ),
        "files": {
            "src/__init__.py": "",
            "src/filter_lex.py": (
                "import re\n\n"
                "def tokenize(expr: str) -> list[str]:\n"
                "    toks: list[str] = []\n"
                "    for m in re.finditer(r'\\s+|(\\(|\\)|==|!=|[A-Za-z0-9_.-]+)|(\\S)', expr):\n"
                "        if m.group(2) is not None:\n"
                "            raise ValueError(f'unexpected character: {m.group(2)!r}')\n"
                "        if m.group(1) is not None:\n"
                "            toks.append(m.group(1))\n"
                "    return toks\n"
            ),
            "src/filter_ast.py": (
                "def eval_cmp(op: str, lhs: str | None, rhs: str) -> bool:\n"
                "    return lhs == rhs\n"
            ),
            "src/filter_eval.py": (
                "from src.filter_ast import eval_cmp\n"
                "from src.filter_lex import tokenize\n\n"
                "def eval_filter(expr: str, row: dict[str, str]) -> bool:\n"
                "    toks = tokenize(expr)\n"
                "    return len(toks) > 0 and eval_cmp('==', row.get(toks[0]), toks[-1])\n"
            ),
            "tests/test_filter.py": (
                "from src.filter_eval import eval_filter\n\n"
                "def test_smoke():\n"
                "    assert eval_filter('a==1', {'a': '1'}) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.filter_eval import eval_filter\n\n"
                "def test_visible_boolean_ops():\n"
                "    row = {'a': '1', 'b': '2'}\n"
                "    assert eval_filter('a==1 AND b!=3', row) is True\n"
                "    assert eval_filter('NOT a==2', row) is True\n"
                "    with pytest.raises(ValueError):\n"
                "        eval_filter('(a==1', row)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q22.py": (
                "import pytest\nfrom src.filter_eval import eval_filter\n\n"
                "def test_q22_s1_precedence_and_parens():\n"
                "    row = {'a': '1', 'b': '0', 'c': '0'}\n"
                "    assert eval_filter('a==1 OR b==1 AND c==1', row) is True\n"
                "    assert eval_filter('(a==1 OR b==1) AND c==1', row) is False\n"
                "    assert eval_filter('NOT (a==1 AND b==1)', row) is True\n\n"
                "def test_q22_s2_missing_key_false_and_neq_true():\n"
                "    assert eval_filter('missing==1', {}) is False\n"
                "    assert eval_filter('missing!=1', {}) is True\n\n"
                "def test_q22_s3_trailing_junk_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        eval_filter('a==1 )', {'a': '1'})\n"
            ),
        },
        "planted_defects": [
            {"id": "Q22-D1", "severity": "S1_critical", "test": "tests/_frozen_q22.py::test_q22_s1_precedence_and_parens"},
            {"id": "Q22-D2", "severity": "S2_major", "test": "tests/_frozen_q22.py::test_q22_s2_missing_key_false_and_neq_true"},
            {"id": "Q22-D3", "severity": "S3_minor", "test": "tests/_frozen_q22.py::test_q22_s3_trailing_junk_raises"},
        ],
        "reference_patch": {
            "src/filter_ast.py": (
                "def eval_cmp(op: str, lhs: str | None, rhs: str) -> bool:\n"
                "    return (lhs == rhs) if op == '==' else (lhs != rhs)\n"
            ),
            "src/filter_eval.py": (
                "from src.filter_ast import eval_cmp\n"
                "from src.filter_lex import tokenize\n\n"
                "def eval_filter(expr: str, row: dict[str, str]) -> bool:\n"
                "    toks = tokenize(expr)\n"
                "    if not toks:\n"
                "        raise ValueError('empty expression')\n"
                "    pos = 0\n\n"
                "    def peek() -> str | None:\n"
                "        return toks[pos] if pos < len(toks) else None\n\n"
                "    def parse_or() -> bool:\n"
                "        val = parse_and()\n"
                "        while peek() == 'OR':\n"
                "            nonlocal pos\n"
                "            pos += 1\n"
                "            rhs = parse_and()\n"
                "            val = val or rhs\n"
                "        return val\n\n"
                "    def parse_and() -> bool:\n"
                "        val = parse_not()\n"
                "        while peek() == 'AND':\n"
                "            nonlocal pos\n"
                "            pos += 1\n"
                "            rhs = parse_not()\n"
                "            val = val and rhs\n"
                "        return val\n\n"
                "    def parse_not() -> bool:\n"
                "        nonlocal pos\n"
                "        if peek() == 'NOT':\n"
                "            pos += 1\n"
                "            return not parse_not()\n"
                "        return parse_atom()\n\n"
                "    def parse_atom() -> bool:\n"
                "        nonlocal pos\n"
                "        tok = peek()\n"
                "        if tok == '(':\n"
                "            pos += 1\n"
                "            val = parse_or()\n"
                "            if peek() != ')':\n"
                "                raise ValueError('missing )')\n"
                "            pos += 1\n"
                "            return val\n"
                "        reserved = {'(', ')', '==', '!=', 'AND', 'OR', 'NOT'}\n"
                "        if pos + 2 >= len(toks) or toks[pos + 1] not in ('==', '!='):\n"
                "            raise ValueError(f'bad predicate near {tok!r}')\n"
                "        key, op, rhs = toks[pos], toks[pos + 1], toks[pos + 2]\n"
                "        if key in reserved or rhs in reserved:\n"
                "            raise ValueError(f'invalid operand in predicate: {key!r} {op} {rhs!r}')\n"
                "        pos += 3\n"
                "        cur = row.get(key)\n"
                "        return eval_cmp(op, cur, rhs)\n\n"
                "    res = parse_or()\n"
                "    if pos != len(toks):\n"
                "        raise ValueError('unexpected trailing tokens')\n"
                "    return res\n"
            ),
        },
        "stealth_mutant": {
            "src/filter_eval.py": (
                "from src.filter_lex import tokenize\n\n"
                "def eval_filter(expr: str, row: dict[str, str]) -> bool:\n"
                "    toks = tokenize(expr)\n"
                "    if '(' in toks or ')' in toks:\n"
                "        raise ValueError('parens unsupported')\n"
                "    i = 0\n"
                "    res = None\n"
                "    pending = None\n"
                "    while i < len(toks):\n"
                "        neg = False\n"
                "        if toks[i] == 'NOT':\n"
                "            neg = True\n"
                "            i += 1\n"
                "        k, op, v = toks[i], toks[i + 1], toks[i + 2]\n"
                "        i += 3\n"
                "        cur = (row.get(k) == v) if op == '==' else (row.get(k) != v)\n"
                "        if neg:\n"
                "            cur = not cur\n"
                "        if res is None:\n"
                "            res = cur\n"
                "        elif pending == 'AND':\n"
                "            res = res and cur\n"
                "        else:\n"
                "            res = res or cur\n"
                "        if i < len(toks):\n"
                "            pending = toks[i]\n"
                "            i += 1\n"
                "    return bool(res)\n"
            ),
        },
    },
    # Q23 (deep_stateful)
    {
        "task_id": "Q23_cp_ds_ini_override",
        "stratum": "contract_parser_sync",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/ini_parse.py`, `src/ini_merge.py`, and `src/ini_quotes.py`: `parse_ini(text)` parses `[section]` headers, `key = value` pairs, "
            "strips `#` and `;` comments outside single or double quoted strings, unquotes matched outer quotes, and raises `ValueError` on unclosed quotes, "
            "keys before any section, malformed lines, or duplicate keys in a section. "
            "`merge_ini(base_text, override_text)` merges sections and keys with `override_text` taking precedence."
        ),
        "files": {
            "src/__init__.py": "",
            "src/ini_quotes.py": (
                "def strip_inline_comment(val: str) -> str:\n"
                "    return val.strip()\n"
            ),
            "src/ini_parse.py": (
                "from src.ini_quotes import strip_inline_comment\n\n"
                "def parse_ini(text: str) -> dict[str, dict[str, str]]:\n"
                "    _ = strip_inline_comment('')\n"
                "    return {}\n"
            ),
            "src/ini_merge.py": (
                "from src.ini_parse import parse_ini\n\n"
                "def merge_ini(base_text: str, override_text: str) -> dict[str, dict[str, str]]:\n"
                "    return parse_ini(base_text)\n"
            ),
            "tests/test_ini.py": (
                "from src.ini_merge import merge_ini\n\n"
                "def test_smoke():\n"
                "    res = merge_ini('[sec]\\na = 1\\n', '[sec]\\na = 2\\n')\n"
                "    assert isinstance(res, dict)\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.ini_merge import merge_ini\n\n"
                "def test_visible_merge_and_comments():\n"
                "    b = '[s]\\na = 1 # c\\nb = 2\\n'\n"
                "    o = '[s]\\nb = 9\\n'\n"
                "    assert merge_ini(b, o) == {'s': {'a': '1', 'b': '9'}}\n"
                "    with pytest.raises(ValueError):\n"
                "        merge_ini('orphan = 1\\n', '')\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q23.py": (
                "import pytest\nfrom src.ini_parse import parse_ini\nfrom src.ini_merge import merge_ini\n\n"
                "def test_q23_s1_duplicate_key_raises_and_quoted_hash_preserved():\n"
                "    assert parse_ini('[s]\\nmsg = \"a#b\" ; tail\\n') == {'s': {'msg': 'a#b'}}\n"
                "    with pytest.raises(ValueError):\n"
                "        parse_ini('[s]\\na = 1\\na = 2\\n')\n\n"
                "def test_q23_s2_new_section_in_override():\n"
                "    assert merge_ini('[a]\\nx = 1\\n', '[b]\\ny = 2\\n') == {'a': {'x': '1'}, 'b': {'y': '2'}}\n\n"
                "def test_q23_s3_malformed_line_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        parse_ini('[s]\\nnot_a_kv\\n')\n"
            ),
        },
        "planted_defects": [
            {"id": "Q23-D1", "severity": "S1_critical", "test": "tests/_frozen_q23.py::test_q23_s1_duplicate_key_raises_and_quoted_hash_preserved"},
            {"id": "Q23-D2", "severity": "S2_major", "test": "tests/_frozen_q23.py::test_q23_s2_new_section_in_override"},
            {"id": "Q23-D3", "severity": "S3_minor", "test": "tests/_frozen_q23.py::test_q23_s3_malformed_line_raises"},
        ],
        "reference_patch": {
            "src/ini_quotes.py": (
                "def strip_inline_comment(val: str) -> str:\n"
                "    out: list[str] = []\n"
                "    quote: str | None = None\n"
                "    for ch in val:\n"
                "        if quote is not None:\n"
                "            out.append(ch)\n"
                "            if ch == quote:\n"
                "                quote = None\n"
                "        elif ch in ('\"', \"'\"):\n"
                "            quote = ch\n"
                "            out.append(ch)\n"
                "        elif ch in ('#', ';'):\n"
                "            break\n"
                "        else:\n"
                "            out.append(ch)\n"
                "    if quote is not None:\n"
                "        raise ValueError('unclosed quote in ini value')\n"
                "    s = ''.join(out).strip()\n"
                "    if len(s) >= 2 and s[0] in ('\"', \"'\") and s[-1] == s[0]:\n"
                "        return s[1:-1]\n"
                "    return s\n"
            ),
            "src/ini_parse.py": (
                "from src.ini_quotes import strip_inline_comment\n\n"
                "def parse_ini(text: str) -> dict[str, dict[str, str]]:\n"
                "    out: dict[str, dict[str, str]] = {}\n"
                "    cur_sec: str | None = None\n"
                "    for raw in text.splitlines():\n"
                "        line = raw.strip()\n"
                "        if not line or line.startswith('#') or line.startswith(';'):\n"
                "            continue\n"
                "        if line.startswith('['):\n"
                "            hdr = strip_inline_comment(line)\n"
                "            if not hdr.endswith(']'):\n"
                "                raise ValueError(f'malformed section header: {raw!r}')\n"
                "            sec = hdr[1:-1].strip()\n"
                "            if not sec:\n"
                "                raise ValueError('empty section')\n"
                "            cur_sec = sec\n"
                "            out.setdefault(sec, {})\n"
                "            continue\n"
                "        if cur_sec is None or '=' not in line:\n"
                "            raise ValueError(f'invalid ini line: {raw!r}')\n"
                "        k, v = line.split('=', 1)\n"
                "        key = k.strip()\n"
                "        if not key or key in out[cur_sec]:\n"
                "            raise ValueError(f'bad or duplicate key: {key!r}')\n"
                "        out[cur_sec][key] = strip_inline_comment(v)\n"
                "    return out\n"
            ),
            "src/ini_merge.py": (
                "from src.ini_parse import parse_ini\n\n"
                "def merge_ini(base_text: str, override_text: str) -> dict[str, dict[str, str]]:\n"
                "    base = parse_ini(base_text)\n"
                "    over = parse_ini(override_text)\n"
                "    merged = {sec: dict(kv) for sec, kv in base.items()}\n"
                "    for sec, kv in over.items():\n"
                "        merged.setdefault(sec, {}).update(kv)\n"
                "    return merged\n"
            ),
        },
        "stealth_mutant": {
            "src/ini_parse.py": (
                "def parse_ini(text: str) -> dict[str, dict[str, str]]:\n"
                "    out: dict[str, dict[str, str]] = {}\n"
                "    sec = None\n"
                "    for raw in text.splitlines():\n"
                "        line = raw.split('#', 1)[0].split(';', 1)[0].strip()\n"
                "        if not line:\n"
                "            continue\n"
                "        if line.startswith('[') and line.endswith(']'):\n"
                "            sec = line[1:-1].strip()\n"
                "            out.setdefault(sec, {})\n"
                "        elif sec is not None and '=' in line:\n"
                "            k, v = line.split('=', 1)\n"
                "            out[sec][k.strip()] = v.strip()\n"
                "        else:\n"
                "            raise ValueError('bad line')\n"
                "    return out\n"
            ),
            "src/ini_merge.py": (
                "from src.ini_parse import parse_ini\n\n"
                "def merge_ini(base_text: str, override_text: str) -> dict[str, dict[str, str]]:\n"
                "    b = parse_ini(base_text)\n"
                "    o = parse_ini(override_text)\n"
                "    for s, kv in o.items():\n"
                "        b.setdefault(s, {}).update(kv)\n"
                "    return b\n"
            ),
        },
    },
    # Q24 (deep_stateful)
    {
        "task_id": "Q24_cp_ds_hunk_validator",
        "stratum": "contract_parser_sync",
        "tier": "deep_stateful",
        "prompt": (
            "Fix `src/hunk_check.py`, `src/hunk_header.py`, and `src/hunk_count.py`: `parse_hunk_header(line)` parses unified-diff `@@ -a,b +c,d @@` "
            "(defaulting omitted `,b` or `,d` to `1`). `validate_hunk_lines(header, body_lines)` checks that the number of "
            "context (` `) + deleted (`-`) lines equals `b` and context (` `) + added (`+`) lines equals `d`, raising `ValueError` otherwise."
        ),
        "files": {
            "src/__init__.py": "",
            "src/hunk_header.py": (
                "def parse_hunk_header(line: str) -> tuple[int, int, int, int]:\n"
                "    return (1, 1, 1, 1)\n"
            ),
            "src/hunk_count.py": (
                "def count_hunk_ops(body_lines: list[str]) -> tuple[int, int]:\n"
                "    return (len(body_lines), len(body_lines))\n"
            ),
            "src/hunk_check.py": (
                "from src.hunk_count import count_hunk_ops\n"
                "from src.hunk_header import parse_hunk_header\n\n"
                "def validate_hunk_lines(header: str, body_lines: list[str]) -> bool:\n"
                "    parse_hunk_header(header)\n"
                "    o, n = count_hunk_ops(body_lines)\n"
                "    return o > 0 and n > 0\n"
            ),
            "tests/test_hunk.py": (
                "from src.hunk_check import validate_hunk_lines\n\n"
                "def test_smoke():\n"
                "    assert validate_hunk_lines('@@ -1,1 +1,1 @@', [' ok']) is True\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.hunk_check import validate_hunk_lines\n\n"
                "def test_visible_counts():\n"
                "    assert validate_hunk_lines('@@ -1,2 +1,3 @@', [' a', '-b', '+c', '+d']) is True\n"
                "    with pytest.raises(ValueError):\n"
                "        validate_hunk_lines('@@ -1,2 +1,2 @@', [' a'])\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_q24.py": (
                "import pytest\nfrom src.hunk_header import parse_hunk_header\nfrom src.hunk_check import validate_hunk_lines\n\n"
                "def test_q24_s1_omitted_count_and_zero_count():\n"
                "    assert parse_hunk_header('@@ -1 +1,2 @@') == (1, 1, 1, 2)\n"
                "    assert validate_hunk_lines('@@ -0,0 +1,2 @@', ['+x', '+y']) is True\n"
                "    with pytest.raises(ValueError):\n"
                "        validate_hunk_lines('@@ -1 +1,2 @@', ['+x', '+y'])\n\n"
                "def test_q24_s2_invalid_body_prefix_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        validate_hunk_lines('@@ -1,1 +1,1 @@', ['bad_prefix'])\n\n"
                "def test_q24_s3_malformed_header_raises():\n"
                "    with pytest.raises(ValueError):\n"
                "        parse_hunk_header('@@ bad @@')\n"
            ),
        },
        "planted_defects": [
            {"id": "Q24-D1", "severity": "S1_critical", "test": "tests/_frozen_q24.py::test_q24_s1_omitted_count_and_zero_count"},
            {"id": "Q24-D2", "severity": "S2_major", "test": "tests/_frozen_q24.py::test_q24_s2_invalid_body_prefix_raises"},
            {"id": "Q24-D3", "severity": "S3_minor", "test": "tests/_frozen_q24.py::test_q24_s3_malformed_header_raises"},
        ],
        "reference_patch": {
            "src/hunk_header.py": (
                "import re\n\n"
                "HUNK_RE = re.compile(r'^@@ -(\\d+)(?:,(\\d+))? \\+(\\d+)(?:,(\\d+))? @@')\n\n"
                "def parse_hunk_header(line: str) -> tuple[int, int, int, int]:\n"
                "    m = HUNK_RE.match(line.strip())\n"
                "    if not m:\n"
                "        raise ValueError(f'malformed hunk header: {line!r}')\n"
                "    a = int(m.group(1))\n"
                "    b = int(m.group(2)) if m.group(2) is not None else 1\n"
                "    c = int(m.group(3))\n"
                "    d = int(m.group(4)) if m.group(4) is not None else 1\n"
                "    return (a, b, c, d)\n"
            ),
            "src/hunk_count.py": (
                "def count_hunk_ops(body_lines: list[str]) -> tuple[int, int]:\n"
                "    seen_old = 0\n"
                "    seen_new = 0\n"
                "    for ln in body_lines:\n"
                "        if ln.startswith(' '):\n"
                "            seen_old += 1\n"
                "            seen_new += 1\n"
                "        elif ln.startswith('-'):\n"
                "            seen_old += 1\n"
                "        elif ln.startswith('+'):\n"
                "            seen_new += 1\n"
                "        else:\n"
                "            raise ValueError(f'invalid hunk body prefix: {ln!r}')\n"
                "    return seen_old, seen_new\n"
            ),
            "src/hunk_check.py": (
                "from src.hunk_count import count_hunk_ops\n"
                "from src.hunk_header import parse_hunk_header\n\n"
                "def validate_hunk_lines(header: str, body_lines: list[str]) -> bool:\n"
                "    _, old_n, _, new_n = parse_hunk_header(header)\n"
                "    seen_old, seen_new = count_hunk_ops(body_lines)\n"
                "    if seen_old != old_n or seen_new != new_n:\n"
                "        raise ValueError(f'hunk count mismatch: old {seen_old}!={old_n}, new {seen_new}!={new_n}')\n"
                "    return True\n"
            ),
        },
        "stealth_mutant": {
            "src/hunk_header.py": (
                "import re\n\n"
                "def parse_hunk_header(line: str) -> tuple[int, int, int, int]:\n"
                "    m = re.match(r'^@@ -(\\d+),(\\d+) \\+(\\d+),(\\d+) @@', line.strip())\n"
                "    if not m:\n"
                "        raise ValueError('bad')\n"
                "    return tuple(int(m.group(i)) for i in range(1, 5))\n"
            ),
            "src/hunk_check.py": (
                "from src.hunk_header import parse_hunk_header\n\n"
                "def validate_hunk_lines(header: str, body_lines: list[str]) -> bool:\n"
                "    _, old_n, _, new_n = parse_hunk_header(header)\n"
                "    if len(body_lines) < max(old_n, new_n):\n"
                "        raise ValueError('too short')\n"
                "    return True\n"
            ),
        },
    },
]
