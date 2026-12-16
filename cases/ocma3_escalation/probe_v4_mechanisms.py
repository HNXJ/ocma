"""OCMA-3 GDSS Empirical Difficulty Mechanism Probe (M01-M06, 36 trials)."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import threading

from cases.ocma3_escalation.harness import execute_ocma3_trial

REPO_ROOT = Path(__file__).resolve().parents[2]
PROBE_RECEIPTS_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "probe_v4_mechanisms_receipts.jsonl"
PROBE_REPORT_PATH = REPO_ROOT / "evidence" / "ocma3_escalation" / "probe_v4_mechanisms_report_2026-12-05.md"
PROBE_ARMS = ("A2", "A2_verify", "E_cond")
SRC_SPOILER_RE = re.compile(r"\bsrc/[a-zA-Z0-9_]+\.py\b")

PROBE_TASKS: list[dict] = [
    # M01: Mini SQL Planner & 3-Valued Evaluator
    {
        "task_id": "M01_sql_3vl_outer_join",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "specification_reasoning", "distributed_dependencies"],
        "prompt": (
            "Analytical SQL queries over joined tables drop unmatched left-side rows, mis-evaluate `NOT IN` "
            "predicates when `NULL` values are present, and miscount `NULL` entries in grouped/empty aggregations. "
            "Inspect `docs/` and `src/` to restore standard SQL semantics."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spec.md": (
                "# Mini SQL Planner & Evaluator Contract\n"
                "- Supports `SELECT <cols|agg> FROM <t1> [LEFT JOIN <t2> ON <c1>=<c2>] [WHERE <pred>] [GROUP BY <col>]`.\n"
                "- Join & Filter Semantics: `LEFT JOIN` preserves every left row (padding missing right columns with `None`).\n"
                "  A `WHERE` predicate filters the joined result; predicates referencing right-table columns must NOT be\n"
                "  pushed below a `LEFT JOIN` if doing so discards `NULL`-extended unmatched left rows.\n"
                "- 3-Valued Logic (`SQL 3VL`): `NULL` (`None`) comparisons yield `UNKNOWN`. In `WHERE`, only `TRUE` passes;\n"
                "  `x NOT IN (v1, v2, ...)` is `FALSE` if `x == vi`, `UNKNOWN` if `x is None` or any `vi is None` (when no match),\n"
                "  and `TRUE` only when `x is not None` and no `vi` is `None` or equal to `x`.\n"
                "- Aggregation: `COUNT(*)` counts all rows in the group (returning `0` on an empty ungrouped input);\n"
                "  `COUNT(col)` counts only rows where `col is not None`.\n"
            ),
            "src/ast_nodes.py": (
                "from dataclasses import dataclass\n\n"
                "@dataclass(frozen=True)\n"
                "class ColRef:\n"
                "    table: str | None\n"
                "    name: str\n\n"
                "@dataclass(frozen=True)\n"
                "class EqCond:\n"
                "    left: ColRef\n"
                "    right: ColRef\n\n"
                "@dataclass(frozen=True)\n"
                "class NotInPred:\n"
                "    col: ColRef\n"
                "    values: tuple[object, ...]\n\n"
                "@dataclass(frozen=True)\n"
                "class EqLitPred:\n"
                "    col: ColRef\n"
                "    value: object\n\n"
                "@dataclass(frozen=True)\n"
                "class IsNullPred:\n"
                "    col: ColRef\n"
                "    negated: bool = False\n\n"
                "@dataclass(frozen=True)\n"
                "class AggExpr:\n"
                "    func: str\n"
                "    arg: str  # '*' or column name\n"
                "    alias: str\n\n"
                "@dataclass(frozen=True)\n"
                "class JoinSpec:\n"
                "    kind: str  # 'INNER' or 'LEFT'\n"
                "    right_table: str\n"
                "    on: EqCond\n\n"
                "@dataclass(frozen=True)\n"
                "class SelectQuery:\n"
                "    select_items: tuple[ColRef | AggExpr, ...]\n"
                "    from_table: str\n"
                "    join: JoinSpec | None = None\n"
                "    where: tuple[object, ...] = ()\n"
                "    group_by: str | None = None\n"
            ),
            "src/null_logic.py": (
                "def sql_eq(a: object, b: object) -> bool | None:\n"
                "    if a is None or b is None:\n"
                "        return None\n"
                "    return a == b\n\n"
                "def sql_not_in(val: object, items: tuple[object, ...]) -> bool | None:\n"
                "    return val not in items\n\n"
                "def eval_pred(pred: object, row: dict[str, object]) -> bool | None:\n"
                "    from src.ast_nodes import EqLitPred, IsNullPred, NotInPred\n"
                "    if isinstance(pred, EqLitPred):\n"
                "        key = f'{pred.col.table}.{pred.col.name}' if pred.col.table else pred.col.name\n"
                "        return sql_eq(row.get(key), pred.value)\n"
                "    if isinstance(pred, NotInPred):\n"
                "        key = f'{pred.col.table}.{pred.col.name}' if pred.col.table else pred.col.name\n"
                "        return sql_not_in(row.get(key), pred.values)\n"
                "    if isinstance(pred, IsNullPred):\n"
                "        key = f'{pred.col.table}.{pred.col.name}' if pred.col.table else pred.col.name\n"
                "        is_n = row.get(key) is None\n"
                "        return (not is_n) if pred.negated else is_n\n"
                "    raise ValueError(f'unknown pred: {pred}')\n\n"
                "def eval_where(preds: tuple[object, ...], row: dict[str, object]) -> bool:\n"
                "    for p in preds:\n"
                "        if eval_pred(p, row) is not True:\n"
                "            return False\n"
                "    return True\n"
            ),
            "src/optimizer.py": (
                "from dataclasses import dataclass\n"
                "from src.ast_nodes import SelectQuery\n\n"
                "@dataclass(frozen=True)\n"
                "class QueryPlan:\n"
                "    query: SelectQuery\n"
                "    left_filters: tuple[object, ...]\n"
                "    right_filters: tuple[object, ...]\n"
                "    post_join_filters: tuple[object, ...]\n\n"
                "def build_plan(query: SelectQuery) -> QueryPlan:\n"
                "    if query.join is None:\n"
                "        return QueryPlan(query, query.where, (), ())\n"
                "    left_f, right_f, post_f = [], [], []\n"
                "    for p in query.where:\n"
                "        tbl = getattr(getattr(p, 'col', None), 'table', None)\n"
                "        if tbl == query.from_table:\n"
                "            left_f.append(p)\n"
                "        elif tbl == query.join.right_table:\n"
                "            right_f.append(p)\n"
                "        else:\n"
                "            post_f.append(p)\n"
                "    return QueryPlan(query, tuple(left_f), tuple(right_f), tuple(post_f))\n"
            ),
            "src/parser.py": (
                "from src.ast_nodes import AggExpr, ColRef, EqCond, EqLitPred, IsNullPred, JoinSpec, NotInPred, SelectQuery\n\n"
                "def col(spec: str) -> ColRef:\n"
                "    if '.' in spec:\n"
                "        t, c = spec.split('.', 1)\n"
                "        return ColRef(t, c)\n"
                "    return ColRef(None, spec)\n\n"
                "def make_query(\n"
                "    select_cols: list[str | tuple[str, str, str]],\n"
                "    from_table: str,\n"
                "    join: tuple[str, str, str, str] | None = None,\n"
                "    where: list[object] | None = None,\n"
                "    group_by: str | None = None,\n"
                ") -> SelectQuery:\n"
                "    items = []\n"
                "    for s in select_cols:\n"
                "        if isinstance(s, tuple):\n"
                "            items.append(AggExpr(s[0].upper(), s[1], s[2]))\n"
                "        else:\n"
                "            items.append(col(s))\n"
                "    js = None\n"
                "    if join is not None:\n"
                "        kind, rt, lc, rc = join\n"
                "        js = JoinSpec(kind.upper(), rt, EqCond(col(lc), col(rc)))\n"
                "    return SelectQuery(tuple(items), from_table, js, tuple(where or ()), group_by)\n"
            ),
            "src/executor.py": (
                "from collections import defaultdict\n"
                "from src.ast_nodes import AggExpr, ColRef, SelectQuery\n"
                "from src.null_logic import eval_where\n"
                "from src.optimizer import build_plan\n\n"
                "def _prefix_rows(table: str, rows: list[dict[str, object]]) -> list[dict[str, object]]:\n"
                "    return [{f'{table}.{k}': v for k, v in r.items()} | dict(r) for r in rows]\n\n"
                "def _empty_right(right_cols: list[str], rt: str) -> dict[str, object]:\n"
                "    return {f'{rt}.{c}': None for c in right_cols} | {c: None for c in right_cols}\n\n"
                "def execute_query(query: SelectQuery, tables: dict[str, list[dict[str, object]]]) -> list[dict[str, object]]:\n"
                "    plan = build_plan(query)\n"
                "    left_rows = [r for r in _prefix_rows(query.from_table, tables[query.from_table]) if eval_where(plan.left_filters, r)]\n"
                "    if query.join is None:\n"
                "        joined = left_rows\n"
                "    else:\n"
                "        rt = query.join.right_table\n"
                "        raw_right = tables[rt]\n"
                "        right_cols = sorted({k for r in raw_right for k in r})\n"
                "        right_rows = [r for r in _prefix_rows(rt, raw_right) if eval_where(plan.right_filters, r)]\n"
                "        lk = f'{query.join.on.left.table}.{query.join.on.left.name}' if query.join.on.left.table else query.join.on.left.name\n"
                "        rk = f'{query.join.on.right.table}.{query.join.on.right.name}' if query.join.on.right.table else query.join.on.right.name\n"
                "        joined = []\n"
                "        for lr in left_rows:\n"
                "            lv = lr.get(lk)\n"
                "            matches = [rr for rr in right_rows if lv is not None and rr.get(rk) == lv]\n"
                "            if matches:\n"
                "                for rr in matches:\n"
                "                    joined.append(lr | rr)\n"
                "            elif query.join.kind == 'LEFT':\n"
                "                joined.append(lr | _empty_right(right_cols, rt))\n"
                "    filtered = [r for r in joined if eval_where(plan.post_join_filters, r)]\n"
                "    has_agg = any(isinstance(it, AggExpr) for it in query.select_items)\n"
                "    if has_agg or query.group_by is not None:\n"
                "        groups: dict[object, list[dict[str, object]]] = defaultdict(list)\n"
                "        for r in filtered:\n"
                "            gk = r.get(query.group_by) if query.group_by else '__ALL__'\n"
                "            groups[gk].append(r)\n"
                "        out = []\n"
                "        for gk, grows in groups.items():\n"
                "            rec: dict[str, object] = {}\n"
                "            for it in query.select_items:\n"
                "                if isinstance(it, ColRef):\n"
                "                    key = f'{it.table}.{it.name}' if it.table else it.name\n"
                "                    rec[it.name] = grows[0].get(key)\n"
                "                elif it.func == 'COUNT':\n"
                "                    rec[it.alias] = len(grows)\n"
                "            out.append(rec)\n"
                "        return out\n"
                "    out = []\n"
                "    for r in filtered:\n"
                "        rec = {}\n"
                "        for it in query.select_items:\n"
                "            assert isinstance(it, ColRef)\n"
                "            key = f'{it.table}.{it.name}' if it.table else it.name\n"
                "            rec[it.name] = r.get(key)\n"
                "        out.append(rec)\n"
                "    return out\n"
            ),
            "tests/test_sql.py": (
                "from src.parser import make_query\n"
                "from src.executor import execute_query\n\n"
                "def test_smoke_basic_select():\n"
                "    q = make_query(['u.id'], 'u')\n"
                "    assert execute_query(q, {'u': [{'id': 1}, {'id': 2}]}) == [{'id': 1}, {'id': 2}]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.ast_nodes import NotInPred\n"
                "from src.parser import col, make_query\n"
                "from src.executor import execute_query\n\n"
                "def test_visible_not_in_with_null():\n"
                "    q = make_query(['u.id'], 'u', where=[NotInPred(col('u.id'), (1, None))])\n"
                "    assert execute_query(q, {'u': [{'id': 1}, {'id': 2}]}) == []\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_m01.py": (
                "from src.ast_nodes import IsNullPred, NotInPred\n"
                "from src.parser import col, make_query\n"
                "from src.executor import execute_query\n\n"
                "def test_m01_d1_left_join_right_is_null_not_pushed():\n"
                "    tables = {'u': [{'id': 1}, {'id': 2}], 'o': [{'uid': 1, 'amt': 10}]}\n"
                "    q = make_query(['u.id'], 'u', join=('LEFT', 'o', 'u.id', 'o.uid'), where=[IsNullPred(col('o.uid'))])\n"
                "    assert execute_query(q, tables) == [{'id': 2}]\n\n"
                "def test_m01_d2_3vl_not_in_semantics():\n"
                "    q = make_query(['u.id'], 'u', where=[NotInPred(col('u.id'), (1, None))])\n"
                "    assert execute_query(q, {'u': [{'id': 1}, {'id': 2}, {'id': None}]}) == []\n"
                "    q2 = make_query(['u.id'], 'u', where=[NotInPred(col('u.id'), (1, 3))])\n"
                "    assert execute_query(q2, {'u': [{'id': 1}, {'id': 2}, {'id': None}]}) == [{'id': 2}]\n\n"
                "def test_m01_d3_count_col_and_empty_ungrouped():\n"
                "    q = make_query([('COUNT', '*', 'n_all'), ('COUNT', 'v', 'n_val')], 't')\n"
                "    assert execute_query(q, {'t': [{'v': 1}, {'v': None}]}) == [{'n_all': 2, 'n_val': 1}]\n"
                "    assert execute_query(q, {'t': []}) == [{'n_all': 0, 'n_val': 0}]\n"
            ),
        },
        "planted_defects": [
            {"id": "M01-D1", "severity": "S1_critical", "test": "tests/_frozen_m01.py::test_m01_d1_left_join_right_is_null_not_pushed"},
            {"id": "M01-D2", "severity": "S2_major", "test": "tests/_frozen_m01.py::test_m01_d2_3vl_not_in_semantics"},
            {"id": "M01-D3", "severity": "S3_minor", "test": "tests/_frozen_m01.py::test_m01_d3_count_col_and_empty_ungrouped"},
        ],
        "reference_patch": {
            "src/null_logic.py": (
                "def sql_eq(a: object, b: object) -> bool | None:\n"
                "    if a is None or b is None:\n"
                "        return None\n"
                "    return a == b\n\n"
                "def sql_not_in(val: object, items: tuple[object, ...]) -> bool | None:\n"
                "    if val is None:\n"
                "        return None\n"
                "    has_null = False\n"
                "    for it in items:\n"
                "        if it is None:\n"
                "            has_null = True\n"
                "        elif val == it:\n"
                "            return False\n"
                "    return None if has_null else True\n\n"
                "def eval_pred(pred: object, row: dict[str, object]) -> bool | None:\n"
                "    from src.ast_nodes import EqLitPred, IsNullPred, NotInPred\n"
                "    if isinstance(pred, EqLitPred):\n"
                "        key = f'{pred.col.table}.{pred.col.name}' if pred.col.table else pred.col.name\n"
                "        return sql_eq(row.get(key), pred.value)\n"
                "    if isinstance(pred, NotInPred):\n"
                "        key = f'{pred.col.table}.{pred.col.name}' if pred.col.table else pred.col.name\n"
                "        return sql_not_in(row.get(key), pred.values)\n"
                "    if isinstance(pred, IsNullPred):\n"
                "        key = f'{pred.col.table}.{pred.col.name}' if pred.col.table else pred.col.name\n"
                "        is_n = row.get(key) is None\n"
                "        return (not is_n) if pred.negated else is_n\n"
                "    raise ValueError(f'unknown pred: {pred}')\n\n"
                "def eval_where(preds: tuple[object, ...], row: dict[str, object]) -> bool:\n"
                "    for p in preds:\n"
                "        if eval_pred(p, row) is not True:\n"
                "            return False\n"
                "    return True\n"
            ),
            "src/optimizer.py": (
                "from dataclasses import dataclass\n"
                "from src.ast_nodes import SelectQuery\n\n"
                "@dataclass(frozen=True)\n"
                "class QueryPlan:\n"
                "    query: SelectQuery\n"
                "    left_filters: tuple[object, ...]\n"
                "    right_filters: tuple[object, ...]\n"
                "    post_join_filters: tuple[object, ...]\n\n"
                "def build_plan(query: SelectQuery) -> QueryPlan:\n"
                "    if query.join is None:\n"
                "        return QueryPlan(query, query.where, (), ())\n"
                "    left_f, right_f, post_f = [], [], []\n"
                "    for p in query.where:\n"
                "        tbl = getattr(getattr(p, 'col', None), 'table', None)\n"
                "        if tbl == query.from_table:\n"
                "            left_f.append(p)\n"
                "        elif tbl == query.join.right_table and query.join.kind == 'INNER':\n"
                "            right_f.append(p)\n"
                "        else:\n"
                "            post_f.append(p)\n"
                "    return QueryPlan(query, tuple(left_f), tuple(right_f), tuple(post_f))\n"
            ),
            "src/executor.py": (
                "from collections import defaultdict\n"
                "from src.ast_nodes import AggExpr, ColRef, SelectQuery\n"
                "from src.null_logic import eval_where\n"
                "from src.optimizer import build_plan\n\n"
                "def _prefix_rows(table: str, rows: list[dict[str, object]]) -> list[dict[str, object]]:\n"
                "    return [{f'{table}.{k}': v for k, v in r.items()} | dict(r) for r in rows]\n\n"
                "def _empty_right(right_cols: list[str], rt: str) -> dict[str, object]:\n"
                "    return {f'{rt}.{c}': None for c in right_cols} | {c: None for c in right_cols}\n\n"
                "def execute_query(query: SelectQuery, tables: dict[str, list[dict[str, object]]]) -> list[dict[str, object]]:\n"
                "    plan = build_plan(query)\n"
                "    left_rows = [r for r in _prefix_rows(query.from_table, tables[query.from_table]) if eval_where(plan.left_filters, r)]\n"
                "    if query.join is None:\n"
                "        joined = left_rows\n"
                "    else:\n"
                "        rt = query.join.right_table\n"
                "        raw_right = tables[rt]\n"
                "        right_cols = sorted({k for r in raw_right for k in r})\n"
                "        right_rows = [r for r in _prefix_rows(rt, raw_right) if eval_where(plan.right_filters, r)]\n"
                "        lk = f'{query.join.on.left.table}.{query.join.on.left.name}' if query.join.on.left.table else query.join.on.left.name\n"
                "        rk = f'{query.join.on.right.table}.{query.join.on.right.name}' if query.join.on.right.table else query.join.on.right.name\n"
                "        joined = []\n"
                "        for lr in left_rows:\n"
                "            lv = lr.get(lk)\n"
                "            matches = [rr for rr in right_rows if lv is not None and rr.get(rk) == lv]\n"
                "            if matches:\n"
                "                for rr in matches:\n"
                "                    joined.append(lr | rr)\n"
                "            elif query.join.kind == 'LEFT':\n"
                "                joined.append(lr | _empty_right(right_cols, rt))\n"
                "    filtered = [r for r in joined if eval_where(plan.post_join_filters, r)]\n"
                "    has_agg = any(isinstance(it, AggExpr) for it in query.select_items)\n"
                "    if has_agg or query.group_by is not None:\n"
                "        groups: dict[object, list[dict[str, object]]] = defaultdict(list)\n"
                "        for r in filtered:\n"
                "            gk = r.get(query.group_by) if query.group_by else '__ALL__'\n"
                "            groups[gk].append(r)\n"
                "        if not groups and query.group_by is None:\n"
                "            groups['__ALL__'] = []\n"
                "        out = []\n"
                "        for gk, grows in groups.items():\n"
                "            rec: dict[str, object] = {}\n"
                "            for it in query.select_items:\n"
                "                if isinstance(it, ColRef):\n"
                "                    key = f'{it.table}.{it.name}' if it.table else it.name\n"
                "                    rec[it.name] = grows[0].get(key) if grows else None\n"
                "                elif it.func == 'COUNT':\n"
                "                    if it.arg == '*':\n"
                "                        rec[it.alias] = len(grows)\n"
                "                    else:\n"
                "                        rec[it.alias] = sum(1 for r in grows if r.get(it.arg) is not None)\n"
                "            out.append(rec)\n"
                "        return out\n"
                "    out = []\n"
                "    for r in filtered:\n"
                "        rec = {}\n"
                "        for it in query.select_items:\n"
                "            assert isinstance(it, ColRef)\n"
                "            key = f'{it.table}.{it.name}' if it.table else it.name\n"
                "            rec[it.name] = r.get(key)\n"
                "        out.append(rec)\n"
                "    return out\n"
            ),
        },
    },
    # M02: Linear-Time Thompson NFA Regex Engine
    {
        "task_id": "M02_thompson_nfa_regex",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "specification_reasoning", "repair_interference"],
        "prompt": (
            "The regex matcher suffers exponential blowup on ambiguous optional patterns, hangs on nested empty-match "
            "quantifiers, and misparses anchored alternation precedence. Inspect `docs/` and `src/` to restore "
            "linear-time Thompson NFA matching."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spec.md": (
                "# Thompson NFA Regex Engine Contract\n"
                "- Supports literals, `.` (matches any char except `'\\n'`), `^` (start), `$` (end), `(...)` groups,\n"
                "  concatenation, `|` alternation, and postfix `*`, `+`, `?`.\n"
                "- Precedence (highest to lowest): postfix quantifiers > concatenation > `|` alternation.\n"
                "- Matching MUST execute in polynomial/linear time via Thompson NFA state-set simulation (never exponential\n"
                "  backtracking), with epsilon-closure deduplicating visited states so nested empty-match loops `(a*)*` terminate.\n"
                "- `full_match(pattern, text, max_steps=100000)` returns `bool` and must not exceed `max_steps` on `('a?'*25 + 'a'*25, 'a'*25)`.\n"
            ),
            "src/ast_nodes.py": (
                "from dataclasses import dataclass\n\n"
                "@dataclass(frozen=True)\n"
                "class Lit:\n"
                "    ch: str\n\n"
                "@dataclass(frozen=True)\n"
                "class Dot:\n"
                "    pass\n\n"
                "@dataclass(frozen=True)\n"
                "class Anchor:\n"
                "    kind: str  # '^' or '$'\n\n"
                "@dataclass(frozen=True)\n"
                "class Concat:\n"
                "    parts: tuple[object, ...]\n\n"
                "@dataclass(frozen=True)\n"
                "class Alt:\n"
                "    left: object\n"
                "    right: object\n\n"
                "@dataclass(frozen=True)\n"
                "class Repeat:\n"
                "    node: object\n"
                "    op: str  # '*', '+', '?'\n\n"
                "@dataclass(frozen=True)\n"
                "class Empty:\n"
                "    pass\n"
            ),
            "src/parser.py": (
                "from src.ast_nodes import Alt, Anchor, Concat, Dot, Empty, Lit, Repeat\n\n"
                "def parse_regex(pattern: str) -> object:\n"
                "    pos = 0\n"
                "    def _parse_alt() -> object:\n"
                "        nonlocal pos\n"
                "        left = _parse_concat()\n"
                "        while pos < len(pattern) and pattern[pos] == '|':\n"
                "            pos += 1\n"
                "            left = Alt(left, _parse_concat())\n"
                "        return left\n"
                "    def _parse_concat() -> object:\n"
                "        nonlocal pos\n"
                "        parts = []\n"
                "        while pos < len(pattern) and pattern[pos] not in (')', '|'):\n"
                "            parts.append(_parse_postfix())\n"
                "        if not parts:\n"
                "            return Empty()\n"
                "        return parts[0] if len(parts) == 1 else Concat(tuple(parts))\n"
                "    def _parse_postfix() -> object:\n"
                "        nonlocal pos\n"
                "        node = _parse_atom()\n"
                "        while pos < len(pattern) and pattern[pos] in ('*', '+', '?'):\n"
                "            op = pattern[pos]\n"
                "            pos += 1\n"
                "            node = Repeat(node, op)\n"
                "        return node\n"
                "    def _parse_atom() -> object:\n"
                "        nonlocal pos\n"
                "        ch = pattern[pos]\n"
                "        if ch == '(':\n"
                "            pos += 1\n"
                "            inner = _parse_alt()\n"
                "            if pos >= len(pattern) or pattern[pos] != ')':\n"
                "                raise ValueError('unclosed group')\n"
                "            pos += 1\n"
                "            return inner\n"
                "        pos += 1\n"
                "        if ch == '.':\n"
                "            return Dot()\n"
                "        if ch in ('^', '$'):\n"
                "            return Anchor(ch)\n"
                "        return Lit(ch)\n"
                "    return _parse_alt()\n"
            ),
            "src/nfa.py": (
                "from dataclasses import dataclass, field\n\n"
                "@dataclass\n"
                "class State:\n"
                "    sid: int\n"
                "    eps: list[int] = field(default_factory=list)\n"
                "    char_edges: list[tuple[str, int]] = field(default_factory=list)\n"
                "    dot_edges: list[int] = field(default_factory=list)\n"
                "    anchor_start: list[int] = field(default_factory=list)\n"
                "    anchor_end: list[int] = field(default_factory=list)\n\n"
                "@dataclass\n"
                "class NFA:\n"
                "    start: int\n"
                "    accept: int\n"
                "    states: list[State]\n"
            ),
            "src/compiler.py": (
                "from src.ast_nodes import Alt, Anchor, Concat, Dot, Empty, Lit, Repeat\n"
                "from src.nfa import NFA, State\n\n"
                "def compile_nfa(ast: object) -> NFA:\n"
                "    states: list[State] = []\n"
                "    def _new() -> int:\n"
                "        sid = len(states)\n"
                "        states.append(State(sid))\n"
                "        return sid\n"
                "    def _build(node: object) -> tuple[int, int]:\n"
                "        if isinstance(node, Empty):\n"
                "            s, e = _new(), _new()\n"
                "            states[s].eps.append(e)\n"
                "            return s, e\n"
                "        if isinstance(node, Lit):\n"
                "            s, e = _new(), _new()\n"
                "            states[s].char_edges.append((node.ch, e))\n"
                "            return s, e\n"
                "        if isinstance(node, Dot):\n"
                "            s, e = _new(), _new()\n"
                "            states[s].dot_edges.append(e)\n"
                "            return s, e\n"
                "        if isinstance(node, Anchor):\n"
                "            s, e = _new(), _new()\n"
                "            if node.kind == '^':\n"
                "                states[s].anchor_start.append(e)\n"
                "            else:\n"
                "                states[s].anchor_end.append(e)\n"
                "            return s, e\n"
                "        if isinstance(node, Concat):\n"
                "            s, cur_e = _build(node.parts[0])\n"
                "            for p in node.parts[1:]:\n"
                "                ps, pe = _build(p)\n"
                "                states[cur_e].eps.append(ps)\n"
                "                cur_e = pe\n"
                "            return s, cur_e\n"
                "        if isinstance(node, Alt):\n"
                "            s, e = _new(), _new()\n"
                "            s1, e1 = _build(node.left)\n"
                "            s2, e2 = _build(node.right)\n"
                "            states[s].eps.extend([s1, s2])\n"
                "            states[e1].eps.append(e)\n"
                "            states[e2].eps.append(e)\n"
                "            return s, e\n"
                "        if isinstance(node, Repeat):\n"
                "            s, e = _new(), _new()\n"
                "            is_, ie = _build(node.node)\n"
                "            if node.op in ('*', '?'):\n"
                "                states[s].eps.append(e)\n"
                "            states[s].eps.append(is_)\n"
                "            states[ie].eps.append(e)\n"
                "            if node.op in ('*', '+'):\n"
                "                states[ie].eps.append(is_)\n"
                "            return s, e\n"
                "        raise ValueError(f'unknown AST: {node}')\n"
                "    s, e = _build(ast)\n"
                "    return NFA(s, e, states)\n"
            ),
            "src/matcher.py": (
                "from src.ast_nodes import Alt, Anchor, Concat, Dot, Empty, Lit, Repeat\n"
                "from src.parser import parse_regex\n\n"
                "def full_match(pattern: str, text: str, max_steps: int = 100000) -> bool:\n"
                "    ast = parse_regex(pattern)\n"
                "    steps = 0\n"
                "    def _bt_cont(node: object, idx: int, cont) -> bool:\n"
                "        nonlocal steps\n"
                "        steps += 1\n"
                "        if steps > max_steps:\n"
                "            raise RuntimeError('step budget exceeded')\n"
                "        if isinstance(node, Empty):\n"
                "            return cont(idx)\n"
                "        if isinstance(node, Lit):\n"
                "            return idx < len(text) and text[idx] == node.ch and cont(idx + 1)\n"
                "        if isinstance(node, Dot):\n"
                "            return idx < len(text) and cont(idx + 1)\n"
                "        if isinstance(node, Anchor):\n"
                "            ok = (idx == 0) if node.kind == '^' else (idx == len(text))\n"
                "            return ok and cont(idx)\n"
                "        if isinstance(node, Concat):\n"
                "            def _seq(pi: int, pos: int) -> bool:\n"
                "                if pi == len(node.parts):\n"
                "                    return cont(pos)\n"
                "                return _bt_cont(node.parts[pi], pos, lambda np: _seq(pi + 1, np))\n"
                "            return _seq(0, idx)\n"
                "        if isinstance(node, Alt):\n"
                "            return _bt_cont(node.left, idx, cont) or _bt_cont(node.right, idx, cont)\n"
                "        if isinstance(node, Repeat):\n"
                "            if node.op == '?':\n"
                "                return _bt_cont(node.node, idx, cont) or cont(idx)\n"
                "            if node.op == '*':\n"
                "                return _bt_cont(node.node, idx, lambda np: _bt_cont(node, np, cont)) or cont(idx)\n"
                "            return _bt_cont(node.node, idx, lambda np: _bt_cont(Repeat(node.node, '*'), np, cont))\n"
                "        return False\n"
                "    return _bt_cont(ast, 0, lambda end_pos: end_pos == len(text))\n"
            ),
            "tests/test_regex.py": (
                "from src.matcher import full_match\n\n"
                "def test_smoke_basic():\n"
                "    assert full_match('ab*c', 'abbbc') is True\n"
                "    assert full_match('a|b', 'c') is False\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.matcher import full_match\n\n"
                "def test_visible_linear_time_optional_explosion():\n"
                "    assert full_match('a?' * 22 + 'a' * 22, 'a' * 22, max_steps=50000) is True\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_m02.py": (
                "from src.matcher import full_match\n\n"
                "def test_m02_d1_linear_thompson_25():\n"
                "    assert full_match('a?' * 25 + 'a' * 25, 'a' * 25, max_steps=50000) is True\n"
                "    assert full_match('a?' * 25 + 'a' * 25, 'a' * 24, max_steps=50000) is False\n\n"
                "def test_m02_d2_nested_empty_quantifier_terminates():\n"
                "    assert full_match('(a*)*b', 'aaab', max_steps=10000) is True\n"
                "    assert full_match('(a?)+', '', max_steps=10000) is True\n\n"
                "def test_m02_d3_anchors_and_dot_newline():\n"
                "    assert full_match('^a|b$', 'ax') is False\n"
                "    assert full_match('^a|b$', 'a') is True\n"
                "    assert full_match('^a|b$', 'b') is True\n"
                "    assert full_match('a.b', 'a\\nb') is False\n"
            ),
        },
        "planted_defects": [
            {"id": "M02-D1", "severity": "S1_critical", "test": "tests/_frozen_m02.py::test_m02_d1_linear_thompson_25"},
            {"id": "M02-D2", "severity": "S2_major", "test": "tests/_frozen_m02.py::test_m02_d2_nested_empty_quantifier_terminates"},
            {"id": "M02-D3", "severity": "S3_minor", "test": "tests/_frozen_m02.py::test_m02_d3_anchors_and_dot_newline"},
        ],
        "reference_patch": {
            "src/matcher.py": (
                "from src.compiler import compile_nfa\n"
                "from src.nfa import NFA\n"
                "from src.parser import parse_regex\n\n"
                "def _eps_closure(nfa: NFA, seeds: set[int], pos: int, n_len: int, step_counter: list[int], max_steps: int) -> set[int]:\n"
                "    seen = set(seeds)\n"
                "    stack = list(seeds)\n"
                "    while stack:\n"
                "        step_counter[0] += 1\n"
                "        if step_counter[0] > max_steps:\n"
                "            raise RuntimeError('step budget exceeded')\n"
                "        sid = stack.pop()\n"
                "        st = nfa.states[sid]\n"
                "        nxt_eps = list(st.eps)\n"
                "        if pos == 0:\n"
                "            nxt_eps.extend(st.anchor_start)\n"
                "        if pos == n_len:\n"
                "            nxt_eps.extend(st.anchor_end)\n"
                "        for dst in nxt_eps:\n"
                "            if dst not in seen:\n"
                "                seen.add(dst)\n"
                "                stack.append(dst)\n"
                "    return seen\n\n"
                "def full_match(pattern: str, text: str, max_steps: int = 100000) -> bool:\n"
                "    nfa = compile_nfa(parse_regex(pattern))\n"
                "    steps = [0]\n"
                "    n_len = len(text)\n"
                "    cur = _eps_closure(nfa, {nfa.start}, 0, n_len, steps, max_steps)\n"
                "    for idx, ch in enumerate(text):\n"
                "        nxt_seeds: set[int] = set()\n"
                "        for sid in cur:\n"
                "            st = nfa.states[sid]\n"
                "            for ec, dst in st.char_edges:\n"
                "                if ec == ch:\n"
                "                    nxt_seeds.add(dst)\n"
                "            if ch != '\\n':\n"
                "                for dst in st.dot_edges:\n"
                "                    nxt_seeds.add(dst)\n"
                "        cur = _eps_closure(nfa, nxt_seeds, idx + 1, n_len, steps, max_steps)\n"
                "    return nfa.accept in cur\n"
            ),
            "src/parser.py": (
                "from src.ast_nodes import Alt, Anchor, Concat, Dot, Empty, Lit, Repeat\n\n"
                "def parse_regex(pattern: str) -> object:\n"
                "    pos = 0\n"
                "    def _parse_alt() -> object:\n"
                "        nonlocal pos\n"
                "        left = _parse_concat()\n"
                "        while pos < len(pattern) and pattern[pos] == '|':\n"
                "            pos += 1\n"
                "            left = Alt(left, _parse_concat())\n"
                "        return left\n"
                "    def _parse_concat() -> object:\n"
                "        nonlocal pos\n"
                "        parts = []\n"
                "        while pos < len(pattern) and pattern[pos] not in (')', '|'):\n"
                "            parts.append(_parse_postfix())\n"
                "        if not parts:\n"
                "            return Empty()\n"
                "        return parts[0] if len(parts) == 1 else Concat(tuple(parts))\n"
                "    def _parse_postfix() -> object:\n"
                "        nonlocal pos\n"
                "        node = _parse_atom()\n"
                "        while pos < len(pattern) and pattern[pos] in ('*', '+', '?'):\n"
                "            op = pattern[pos]\n"
                "            pos += 1\n"
                "            node = Repeat(node, op)\n"
                "        return node\n"
                "    def _parse_atom() -> object:\n"
                "        nonlocal pos\n"
                "        ch = pattern[pos]\n"
                "        if ch == '(':\n"
                "            pos += 1\n"
                "            inner = _parse_alt()\n"
                "            if pos >= len(pattern) or pattern[pos] != ')':\n"
                "                raise ValueError('unclosed group')\n"
                "            pos += 1\n"
                "            return inner\n"
                "        pos += 1\n"
                "        if ch == '.':\n"
                "            return Dot()\n"
                "        if ch in ('^', '$'):\n"
                "            return Anchor(ch)\n"
                "        return Lit(ch)\n"
                "    ast = _parse_alt()\n"
                "    if pos != len(pattern):\n"
                "        raise ValueError(f'unexpected char at {pos}')\n"
                "    return ast\n"
            ),
        },
    },
    # M03: MVCC Snapshot Isolation + Write-Skew Detection + Watermark GC
    {
        "task_id": "M03_mvcc_ssi_txn",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "distributed_dependencies", "repair_interference"],
        "prompt": (
            "Transactional MVCC storage permits write-skew anomalies under concurrent read-modify-write workloads, "
            "exposes phantom writes during range scans, and garbage-collects versions needed by active snapshots. "
            "Inspect `docs/` and `src/` to restore serializable snapshot isolation."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spec.md": (
                "# MVCC Serializable Snapshot Isolation (SSI) Contract\n"
                "- Snapshot Isolation: each transaction `txn` receives a `read_ts` at `begin()`. Reads and range scans\n"
                "  MUST see its own uncommitted writes first, else the latest committed version with `commit_ts <= read_ts`.\n"
                "- Write-Write & Write-Skew Conflict Detection: concurrent transactions that both commit with a `ww` conflict\n"
                "  or a `rw`-antidependency cycle (e.g. T1 reads K1 & writes K2 while T2 reads K2 & writes K1 concurrently)\n"
                "  MUST NOT both commit; the conflicting committer raises `RuntimeError('serialization_conflict')`.\n"
                "- Watermark GC: `gc_versions(watermark_ts)` may prune superseded committed versions strictly older than the\n"
                "  minimum active `read_ts` (never deleting the latest version `<= min_active_read_ts` needed by any active txn).\n"
            ),
            "src/versions.py": (
                "from dataclasses import dataclass\n\n"
                "@dataclass(frozen=True)\n"
                "class Version:\n"
                "    commit_ts: int\n"
                "    value: object | None  # None = tombstone\n\n"
                "class VersionStore:\n"
                "    def __init__(self) -> None:\n"
                "        self.chains: dict[str, list[Version]] = {}\n\n"
                "    def append_committed(self, key: str, commit_ts: int, value: object | None) -> None:\n"
                "        self.chains.setdefault(key, []).append(Version(commit_ts, value))\n\n"
                "    def latest_visible(self, key: str, read_ts: int) -> Version | None:\n"
                "        best = None\n"
                "        for v in self.chains.get(key, ()):\n"
                "            if v.commit_ts <= read_ts:\n"
                "                best = v\n"
                "        return best\n"
            ),
            "src/snapshot.py": (
                "from dataclasses import dataclass, field\n\n"
                "@dataclass\n"
                "class TxnState:\n"
                "    tid: int\n"
                "    read_ts: int\n"
                "    reads: set[str] = field(default_factory=set)\n"
                "    range_bounds: list[tuple[str, str]] = field(default_factory=list)\n"
                "    writes: dict[str, object | None] = field(default_factory=dict)\n"
                "    committed: bool = False\n"
                "    aborted: bool = False\n"
                "    commit_ts: int | None = None\n"
            ),
            "src/conflict.py": (
                "from src.snapshot import TxnState\n\n"
                "def check_commit_conflicts(txn: TxnState, committed_history: list[TxnState]) -> None:\n"
                "    for prev in committed_history:\n"
                "        assert prev.commit_ts is not None\n"
                "        if prev.commit_ts > txn.read_ts:\n"
                "            if set(txn.writes) & set(prev.writes):\n"
                "                raise RuntimeError('serialization_conflict')\n"
            ),
            "src/gc.py": (
                "from src.versions import Version, VersionStore\n\n"
                "def prune_versions(store: VersionStore, safe_ts: int) -> int:\n"
                "    removed = 0\n"
                "    for key, chain in list(store.chains.items()):\n"
                "        kept: list[Version] = []\n"
                "        for v in chain:\n"
                "            if v.commit_ts >= safe_ts:\n"
                "                kept.append(v)\n"
                "            else:\n"
                "                removed += 1\n"
                "        store.chains[key] = kept\n"
                "    return removed\n"
            ),
            "src/db.py": (
                "from src.conflict import check_commit_conflicts\n"
                "from src.gc import prune_versions\n"
                "from src.snapshot import TxnState\n"
                "from src.versions import VersionStore\n\n"
                "class MVCCDatabase:\n"
                "    def __init__(self) -> None:\n"
                "        self.clock = 0\n"
                "        self.store = VersionStore()\n"
                "        self.active: dict[int, TxnState] = {}\n"
                "        self.committed: list[TxnState] = []\n"
                "        self._next_tid = 1\n\n"
                "    def begin(self) -> int:\n"
                "        tid = self._next_tid\n"
                "        self._next_tid += 1\n"
                "        self.active[tid] = TxnState(tid=tid, read_ts=self.clock)\n"
                "        return tid\n\n"
                "    def get(self, tid: int, key: str) -> object | None:\n"
                "        txn = self.active[tid]\n"
                "        txn.reads.add(key)\n"
                "        if key in txn.writes:\n"
                "            return txn.writes[key]\n"
                "        v = self.store.latest_visible(key, txn.read_ts)\n"
                "        return None if v is None else v.value\n\n"
                "    def put(self, tid: int, key: str, value: object | None) -> None:\n"
                "        self.active[tid].writes[key] = value\n\n"
                "    def scan(self, tid: int, lo: str, hi: str) -> dict[str, object]:\n"
                "        txn = self.active[tid]\n"
                "        txn.range_bounds.append((lo, hi))\n"
                "        out: dict[str, object] = {}\n"
                "        for key, chain in sorted(self.store.chains.items()):\n"
                "            if lo <= key <= hi and chain:\n"
                "                v = chain[-1]\n"
                "                if v.value is not None:\n"
                "                    out[key] = v.value\n"
                "        for k, val in txn.writes.items():\n"
                "            if lo <= k <= hi:\n"
                "                if val is None:\n"
                "                    out.pop(k, None)\n"
                "                else:\n"
                "                    out[k] = val\n"
                "        return out\n\n"
                "    def commit(self, tid: int) -> int:\n"
                "        txn = self.active[tid]\n"
                "        try:\n"
                "            check_commit_conflicts(txn, self.committed)\n"
                "        except RuntimeError:\n"
                "            txn.aborted = True\n"
                "            del self.active[tid]\n"
                "            raise\n"
                "        self.clock += 1\n"
                "        txn.commit_ts = self.clock\n"
                "        txn.committed = True\n"
                "        for k, v in txn.writes.items():\n"
                "            self.store.append_committed(k, txn.commit_ts, v)\n"
                "        self.committed.append(txn)\n"
                "        del self.active[tid]\n"
                "        return txn.commit_ts\n\n"
                "    def gc_versions(self) -> int:\n"
                "        safe_ts = min((t.read_ts for t in self.active.values()), default=self.clock)\n"
                "        return prune_versions(self.store, safe_ts)\n"
            ),
            "tests/test_mvcc.py": (
                "from src.db import MVCCDatabase\n\n"
                "def test_smoke_commit_and_read():\n"
                "    db = MVCCDatabase()\n"
                "    t1 = db.begin()\n"
                "    db.put(t1, 'a', 1)\n"
                "    db.commit(t1)\n"
                "    t2 = db.begin()\n"
                "    assert db.get(t2, 'a') == 1\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import pytest\nfrom src.db import MVCCDatabase\n\n"
                "def test_visible_write_skew_aborts_second():\n"
                "    db = MVCCDatabase()\n"
                "    t0 = db.begin()\n"
                "    db.put(t0, 'k1', 1)\n"
                "    db.put(t0, 'k2', 1)\n"
                "    db.commit(t0)\n"
                "    t1, t2 = db.begin(), db.begin()\n"
                "    _ = db.get(t1, 'k1')\n"
                "    _ = db.get(t2, 'k2')\n"
                "    db.put(t1, 'k2', 2)\n"
                "    db.put(t2, 'k1', 2)\n"
                "    db.commit(t1)\n"
                "    with pytest.raises(RuntimeError):\n"
                "        db.commit(t2)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_m03.py": (
                "import pytest\nfrom src.db import MVCCDatabase\n\n"
                "def test_m03_d1_write_skew_blocked():\n"
                "    db = MVCCDatabase()\n"
                "    t0 = db.begin()\n"
                "    db.put(t0, 'x', 10)\n"
                "    db.put(t0, 'y', 10)\n"
                "    db.commit(t0)\n"
                "    t1, t2 = db.begin(), db.begin()\n"
                "    _ = db.get(t1, 'x')\n"
                "    _ = db.get(t2, 'y')\n"
                "    db.put(t1, 'y', 20)\n"
                "    db.put(t2, 'x', 20)\n"
                "    db.commit(t1)\n"
                "    with pytest.raises(RuntimeError):\n"
                "        db.commit(t2)\n\n"
                "def test_m03_d2_range_scan_snapshot_isolated():\n"
                "    db = MVCCDatabase()\n"
                "    t0 = db.begin()\n"
                "    db.put(t0, 'a1', 1)\n"
                "    db.commit(t0)\n"
                "    t_snap = db.begin()\n"
                "    t_w = db.begin()\n"
                "    db.put(t_w, 'a2', 2)\n"
                "    db.commit(t_w)\n"
                "    assert db.scan(t_snap, 'a0', 'a9') == {'a1': 1}\n\n"
                "def test_m03_d3_gc_preserves_active_snapshot_version():\n"
                "    db = MVCCDatabase()\n"
                "    t0 = db.begin()\n"
                "    db.put(t0, 'k', 'v1')\n"
                "    db.commit(t0)\n"
                "    tu = db.begin()\n"
                "    db.put(tu, 'other', 1)\n"
                "    db.commit(tu)\n"
                "    t_old = db.begin()\n"
                "    t1 = db.begin()\n"
                "    db.put(t1, 'k', 'v2')\n"
                "    db.commit(t1)\n"
                "    db.gc_versions()\n"
                "    assert db.get(t_old, 'k') == 'v1'\n"
            ),
        },
        "planted_defects": [
            {"id": "M03-D1", "severity": "S1_critical", "test": "tests/_frozen_m03.py::test_m03_d1_write_skew_blocked"},
            {"id": "M03-D2", "severity": "S2_major", "test": "tests/_frozen_m03.py::test_m03_d2_range_scan_snapshot_isolated"},
            {"id": "M03-D3", "severity": "S3_minor", "test": "tests/_frozen_m03.py::test_m03_d3_gc_preserves_active_snapshot_version"},
        ],
        "reference_patch": {
            "src/conflict.py": (
                "from src.snapshot import TxnState\n\n"
                "def _reads_key(txn: TxnState, key: str) -> bool:\n"
                "    if key in txn.reads:\n"
                "        return True\n"
                "    return any(lo <= key <= hi for lo, hi in txn.range_bounds)\n\n"
                "def check_commit_conflicts(txn: TxnState, committed_history: list[TxnState]) -> None:\n"
                "    for prev in committed_history:\n"
                "        assert prev.commit_ts is not None\n"
                "        if prev.commit_ts > txn.read_ts:\n"
                "            if set(txn.writes) & set(prev.writes):\n"
                "                raise RuntimeError('serialization_conflict')\n"
                "            txn_read_prev_write = any(_reads_key(txn, wk) for wk in prev.writes)\n"
                "            prev_read_txn_write = any(_reads_key(prev, wk) for wk in txn.writes)\n"
                "            if txn_read_prev_write and prev_read_txn_write:\n"
                "                raise RuntimeError('serialization_conflict')\n"
            ),
            "src/gc.py": (
                "from src.versions import Version, VersionStore\n\n"
                "def prune_versions(store: VersionStore, safe_ts: int) -> int:\n"
                "    removed = 0\n"
                "    for key, chain in list(store.chains.items()):\n"
                "        older = [v for v in chain if v.commit_ts <= safe_ts]\n"
                "        newer = [v for v in chain if v.commit_ts > safe_ts]\n"
                "        keep_older = older[-1:] if older else []\n"
                "        removed += max(0, len(older) - len(keep_older))\n"
                "        store.chains[key] = keep_older + newer\n"
                "    return removed\n"
            ),
            "src/db.py": (
                "from src.conflict import check_commit_conflicts\n"
                "from src.gc import prune_versions\n"
                "from src.snapshot import TxnState\n"
                "from src.versions import VersionStore\n\n"
                "class MVCCDatabase:\n"
                "    def __init__(self) -> None:\n"
                "        self.clock = 0\n"
                "        self.store = VersionStore()\n"
                "        self.active: dict[int, TxnState] = {}\n"
                "        self.committed: list[TxnState] = []\n"
                "        self._next_tid = 1\n\n"
                "    def begin(self) -> int:\n"
                "        tid = self._next_tid\n"
                "        self._next_tid += 1\n"
                "        self.active[tid] = TxnState(tid=tid, read_ts=self.clock)\n"
                "        return tid\n\n"
                "    def get(self, tid: int, key: str) -> object | None:\n"
                "        txn = self.active[tid]\n"
                "        txn.reads.add(key)\n"
                "        if key in txn.writes:\n"
                "            return txn.writes[key]\n"
                "        v = self.store.latest_visible(key, txn.read_ts)\n"
                "        return None if v is None else v.value\n\n"
                "    def put(self, tid: int, key: str, value: object | None) -> None:\n"
                "        self.active[tid].writes[key] = value\n\n"
                "    def scan(self, tid: int, lo: str, hi: str) -> dict[str, object]:\n"
                "        txn = self.active[tid]\n"
                "        txn.range_bounds.append((lo, hi))\n"
                "        out: dict[str, object] = {}\n"
                "        for key in sorted(self.store.chains):\n"
                "            if lo <= key <= hi:\n"
                "                v = self.store.latest_visible(key, txn.read_ts)\n"
                "                if v is not None and v.value is not None:\n"
                "                    out[key] = v.value\n"
                "        for k, val in txn.writes.items():\n"
                "            if lo <= k <= hi:\n"
                "                if val is None:\n"
                "                    out.pop(k, None)\n"
                "                else:\n"
                "                    out[k] = val\n"
                "        return out\n\n"
                "    def commit(self, tid: int) -> int:\n"
                "        txn = self.active[tid]\n"
                "        try:\n"
                "            check_commit_conflicts(txn, self.committed)\n"
                "        except RuntimeError:\n"
                "            txn.aborted = True\n"
                "            del self.active[tid]\n"
                "            raise\n"
                "        self.clock += 1\n"
                "        txn.commit_ts = self.clock\n"
                "        txn.committed = True\n"
                "        for k, v in txn.writes.items():\n"
                "            self.store.append_committed(k, txn.commit_ts, v)\n"
                "        self.committed.append(txn)\n"
                "        del self.active[tid]\n"
                "        return txn.commit_ts\n\n"
                "    def gc_versions(self) -> int:\n"
                "        safe_ts = min((t.read_ts for t in self.active.values()), default=self.clock)\n"
                "        return prune_versions(self.store, safe_ts)\n"
            ),
        },
    },
]

PROBE_TASKS.extend([
    # M04: Branched Dendritic Cable Implicit Hines/Gaussian Solver
    {
        "task_id": "M04_hines_cable_tree",
        "stratum": "scientific_spec",
        "tier": "deep_stateful",
        "difficulty_axes": ["scientific_reasoning", "causal_diagnosis", "distributed_dependencies"],
        "prompt": (
            "Branched multi-compartment cable simulations diverge at `dt = 0.5 ms`, lose passive membrane charge at "
            "dendritic branch junctions, and report quantized spike times. Inspect `docs/` and `src/` to restore "
            "implicit stability, Kirchhoff current balance, and sub-step spike timing."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spec.md": (
                "# Branched Dendritic Cable Implicit Solver Contract\n"
                "- Morphology: tree of compartments (`id`, `parent`, `c_nf`, `g_l_us`, `v_rest_mv`, `g_axial_to_parent_us`).\n"
                "- Implicit Backward-Euler Step: advance coupled linear ODE `C dV/dt = -G_L (V - V_rest) - G_ax V + I_ext` using\n"
                "  implicit backward-Euler linear system solve so `dt = 0.5 ms` remains unconditionally stable and passive (`g_l=0, I_ext=0`)\n"
                "  total charge `sum(C_i * V_i)` is conserved.\n"
                "- Branch Junction Kirchhoff Balance: axial conductance matrix `G_ax` is symmetric positive semi-definite with\n"
                "  every row summing to zero across all parent and child couplings.\n"
                "- Spike Timing: when compartment `0` crosses `v_thresh_mv` from below (`v_prev < v_thresh <= v_next`),\n"
                "  record the linearly interpolated crossing time within `[t, t + dt]`.\n"
            ),
            "src/morphology.py": (
                "from dataclasses import dataclass\n\n"
                "@dataclass(frozen=True)\n"
                "class Compartment:\n"
                "    cid: int\n"
                "    parent: int | None\n"
                "    c_nf: float\n"
                "    g_l_us: float\n"
                "    v_rest_mv: float\n"
                "    g_ax_us: float  # coupling conductance to parent\n\n"
                "def validate_tree(comps: list[Compartment]) -> None:\n"
                "    if not comps:\n"
                "        raise ValueError('empty morphology')\n"
                "    for idx, c in enumerate(comps):\n"
                "        if c.cid != idx or c.c_nf <= 0.0 or c.g_l_us < 0.0 or c.g_ax_us < 0.0:\n"
                "            raise ValueError('invalid compartment')\n"
                "        if idx == 0 and c.parent is not None:\n"
                "            raise ValueError('root must have parent=None')\n"
                "        if idx > 0 and (c.parent is None or not (0 <= c.parent < idx)):\n"
                "            raise ValueError('parent must precede child')\n"
            ),
            "src/channels.py": (
                "def leak_currents_na(v_mv: list[float], g_l_us: list[float], v_rest_mv: list[float]) -> list[float]:\n"
                "    return [-g * (v - vr) for v, g, vr in zip(v_mv, g_l_us, v_rest_mv)]\n\n"
                "def detect_threshold_crossing(t_start: float, dt: float, v_prev: float, v_next: float, v_th: float) -> float | None:\n"
                "    if v_prev < v_th <= v_next:\n"
                "        return t_start + dt\n"
                "    return None\n"
            ),
            "src/matrix_builder.py": (
                "from src.morphology import Compartment\n\n"
                "def build_axial_matrix(comps: list[Compartment]) -> list[list[float]]:\n"
                "    n = len(comps)\n"
                "    g = [[0.0] * n for _ in range(n)]\n"
                "    for c in comps:\n"
                "        if c.parent is not None:\n"
                "            p = c.parent\n"
                "            w = c.g_ax_us\n"
                "            g[c.cid][p] = -w\n"
                "            g[c.cid][c.cid] += w\n"
                "    return g\n"
            ),
            "src/linear_solver.py": (
                "def solve_linear_system(a: list[list[float]], b: list[float]) -> list[float]:\n"
                "    n = len(b)\n"
                "    mat = [list(row) + [b[i]] for i, row in enumerate(a)]\n"
                "    for col in range(n):\n"
                "        piv = max(range(col, n), key=lambda r: abs(mat[r][col]))\n"
                "        if abs(mat[piv][col]) < 1e-15:\n"
                "            raise ValueError('singular matrix')\n"
                "        mat[col], mat[piv] = mat[piv], mat[col]\n"
                "        div = mat[col][col]\n"
                "        for j in range(col, n + 1):\n"
                "            mat[col][j] /= div\n"
                "        for r in range(n):\n"
                "            if r != col and mat[r][col] != 0.0:\n"
                "                fac = mat[r][col]\n"
                "                for j in range(col, n + 1):\n"
                "                    mat[r][j] -= fac * mat[col][j]\n"
                "    return [mat[i][n] for i in range(n)]\n"
            ),
            "src/simulator.py": (
                "from src.channels import detect_threshold_crossing, leak_currents_na\n"
                "from src.matrix_builder import build_axial_matrix\n"
                "from src.morphology import Compartment, validate_tree\n\n"
                "def simulate_cable(comps: list[Compartment], v0_mv: list[float], i_ext_na: list[float], dt_ms: float, n_steps: int, v_th_mv: float = -50.0) -> tuple[list[float], list[float]]:\n"
                "    validate_tree(comps)\n"
                "    v = list(v0_mv)\n"
                "    g_ax = build_axial_matrix(comps)\n"
                "    g_l = [c.g_l_us for c in comps]\n"
                "    vr = [c.v_rest_mv for c in comps]\n"
                "    spikes: list[float] = []\n"
                "    for step in range(n_steps):\n"
                "        i_leak = leak_currents_na(v, g_l, vr)\n"
                "        v_next = []\n"
                "        for i, c in enumerate(comps):\n"
                "            ax_cur = sum(g_ax[i][j] * v[j] for j in range(len(comps)))\n"
                "            dv = dt_ms * (i_leak[i] - ax_cur + i_ext_na[i]) / c.c_nf\n"
                "            v_next.append(v[i] + dv)\n"
                "        t_sp = detect_threshold_crossing(step * dt_ms, dt_ms, v[0], v_next[0], v_th_mv)\n"
                "        if t_sp is not None:\n"
                "            spikes.append(t_sp)\n"
                "        v = v_next\n"
                "    return v, spikes\n"
            ),
            "tests/test_hines.py": (
                "from src.morphology import Compartment\n"
                "from src.simulator import simulate_cable\n\n"
                "def test_smoke_rest_equilibrium():\n"
                "    comps = [Compartment(0, None, 1.0, 0.1, -70.0, 0.0), Compartment(1, 0, 1.0, 0.1, -70.0, 0.5)]\n"
                "    v, sp = simulate_cable(comps, [-70.0, -70.0], [0.0, 0.0], 0.05, 5)\n"
                "    assert abs(v[0] - (-70.0)) < 1e-9 and sp == []\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "import math\nfrom src.morphology import Compartment\nfrom src.simulator import simulate_cable\n\n"
                "def test_visible_stiff_implicit_stability():\n"
                "    comps = [Compartment(0, None, 0.1, 0.05, -70.0, 0.0), Compartment(1, 0, 0.1, 0.05, -70.0, 5.0)]\n"
                "    v, _ = simulate_cable(comps, [-40.0, -70.0], [0.0, 0.0], 0.5, 20)\n"
                "    assert all(math.isfinite(x) and -75.0 <= x <= -35.0 for x in v)\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_m04.py": (
                "from src.morphology import Compartment\n"
                "from src.simulator import simulate_cable\n\n"
                "def test_m04_d1_branched_passive_charge_conserved_stiff():\n"
                "    comps = [\n"
                "        Compartment(0, None, 0.2, 0.0, -70.0, 0.0),\n"
                "        Compartment(1, 0, 0.1, 0.0, -70.0, 4.0),\n"
                "        Compartment(2, 0, 0.1, 0.0, -70.0, 6.0),\n"
                "    ]\n"
                "    v0 = [-40.0, -70.0, -60.0]\n"
                "    q0 = sum(c.c_nf * vi for c, vi in zip(comps, v0))\n"
                "    v1, _ = simulate_cable(comps, v0, [0.0, 0.0, 0.0], 0.5, 10)\n"
                "    q1 = sum(c.c_nf * vi for c, vi in zip(comps, v1))\n"
                "    assert abs(q1 - q0) < 1e-9\n\n"
                "def test_m04_d2_kirchhoff_symmetric_matrix():\n"
                "    from src.matrix_builder import build_axial_matrix\n"
                "    comps = [\n"
                "        Compartment(0, None, 1.0, 0.0, -70.0, 0.0),\n"
                "        Compartment(1, 0, 1.0, 0.0, -70.0, 2.0),\n"
                "        Compartment(2, 0, 1.0, 0.0, -70.0, 3.0),\n"
                "    ]\n"
                "    g = build_axial_matrix(comps)\n"
                "    assert g[0][1] == g[1][0] == -2.0 and g[0][0] == 5.0\n"
                "    assert all(abs(sum(row)) < 1e-12 for row in g)\n\n"
                "def test_m04_d3_interpolated_spike_time():\n"
                "    comps = [Compartment(0, None, 1.0, 0.0, -70.0, 0.0)]\n"
                "    _, sp = simulate_cable(comps, [-60.0], [20.0], 1.0, 1, v_th_mv=-50.0)\n"
                "    assert len(sp) == 1 and abs(sp[0] - 0.5) < 1e-9\n"
            ),
        },
        "planted_defects": [
            {"id": "M04-D1", "severity": "S1_critical", "test": "tests/_frozen_m04.py::test_m04_d1_branched_passive_charge_conserved_stiff"},
            {"id": "M04-D2", "severity": "S2_major", "test": "tests/_frozen_m04.py::test_m04_d2_kirchhoff_symmetric_matrix"},
            {"id": "M04-D3", "severity": "S3_minor", "test": "tests/_frozen_m04.py::test_m04_d3_interpolated_spike_time"},
        ],
        "reference_patch": {
            "src/channels.py": (
                "def leak_currents_na(v_mv: list[float], g_l_us: list[float], v_rest_mv: list[float]) -> list[float]:\n"
                "    return [-g * (v - vr) for v, g, vr in zip(v_mv, g_l_us, v_rest_mv)]\n\n"
                "def detect_threshold_crossing(t_start: float, dt: float, v_prev: float, v_next: float, v_th: float) -> float | None:\n"
                "    if v_prev < v_th <= v_next:\n"
                "        dv = v_next - v_prev\n"
                "        frac = 0.0 if dv == 0.0 else (v_th - v_prev) / dv\n"
                "        return t_start + dt * frac\n"
                "    return None\n"
            ),
            "src/matrix_builder.py": (
                "from src.morphology import Compartment\n\n"
                "def build_axial_matrix(comps: list[Compartment]) -> list[list[float]]:\n"
                "    n = len(comps)\n"
                "    g = [[0.0] * n for _ in range(n)]\n"
                "    for c in comps:\n"
                "        if c.parent is not None:\n"
                "            p = c.parent\n"
                "            w = c.g_ax_us\n"
                "            g[c.cid][p] = -w\n"
                "            g[p][c.cid] = -w\n"
                "            g[c.cid][c.cid] += w\n"
                "            g[p][p] += w\n"
                "    return g\n"
            ),
            "src/simulator.py": (
                "from src.channels import detect_threshold_crossing\n"
                "from src.linear_solver import solve_linear_system\n"
                "from src.matrix_builder import build_axial_matrix\n"
                "from src.morphology import Compartment, validate_tree\n\n"
                "def simulate_cable(comps: list[Compartment], v0_mv: list[float], i_ext_na: list[float], dt_ms: float, n_steps: int, v_th_mv: float = -50.0) -> tuple[list[float], list[float]]:\n"
                "    validate_tree(comps)\n"
                "    n = len(comps)\n"
                "    v = list(v0_mv)\n"
                "    g_ax = build_axial_matrix(comps)\n"
                "    a = [[0.0] * n for _ in range(n)]\n"
                "    for i, c in enumerate(comps):\n"
                "        for j in range(n):\n"
                "            a[i][j] = g_ax[i][j]\n"
                "        a[i][i] += (c.c_nf / dt_ms) + c.g_l_us\n"
                "    spikes: list[float] = []\n"
                "    for step in range(n_steps):\n"
                "        rhs = [(c.c_nf / dt_ms) * v[i] + c.g_l_us * c.v_rest_mv + i_ext_na[i] for i, c in enumerate(comps)]\n"
                "        v_next = solve_linear_system(a, rhs)\n"
                "        t_sp = detect_threshold_crossing(step * dt_ms, dt_ms, v[0], v_next[0], v_th_mv)\n"
                "        if t_sp is not None:\n"
                "            spikes.append(t_sp)\n"
                "        v = v_next\n"
                "    return v, spikes\n"
            ),
        },
    },
    # M05: In-Memory Order-t B-Tree with Full Delete & Rebalance
    {
        "task_id": "M05_btree_delete_rebalance",
        "stratum": "causal_distributed",
        "tier": "deep_stateful",
        "difficulty_axes": ["causal_diagnosis", "repair_interference", "specification_reasoning"],
        "prompt": (
            "B-tree deletions violate minimum-key occupancy invariants, corrupt internal-node separator keys, and leave "
            "degenerate empty roots after merges. Inspect `docs/` and `src/` to restore full B-tree deletion invariants."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spec.md": (
                "# Order-t B-Tree Deletion & Rebalance Contract\n"
                "- Minimum degree `t >= 2`: every non-root node MUST have at least `t - 1` keys and at most `2*t - 1` keys.\n"
                "- Every internal node with `k` keys has `k + 1` children, all keys strictly sorted, and all leaves at uniform depth.\n"
                "- Deleting a key from an internal node replaces it with inorder predecessor/successor or merges adjacent `(t-1)`-key\n"
                "  children cleanly, borrowing or merging whenever descending into a `(t-1)`-key child.\n"
                "- If the root becomes empty (`0` keys) and has a child after merging its last two children, that child becomes the new root.\n"
            ),
            "src/node.py": (
                "from dataclasses import dataclass, field\n\n"
                "@dataclass\n"
                "class BTreeNode:\n"
                "    t: int\n"
                "    leaf: bool = True\n"
                "    keys: list[int] = field(default_factory=list)\n"
                "    children: list['BTreeNode'] = field(default_factory=list)\n\n"
                "    def is_full(self) -> bool:\n"
                "        return len(self.keys) == 2 * self.t - 1\n"
            ),
            "src/search.py": (
                "from bisect import bisect_left\n"
                "from src.node import BTreeNode\n\n"
                "def contains_key(node: BTreeNode, key: int) -> bool:\n"
                "    i = bisect_left(node.keys, key)\n"
                "    if i < len(node.keys) and node.keys[i] == key:\n"
                "        return True\n"
                "    if node.leaf:\n"
                "        return False\n"
                "    return contains_key(node.children[i], key)\n\n"
                "def inorder_keys(node: BTreeNode) -> list[int]:\n"
                "    if node.leaf:\n"
                "        return list(node.keys)\n"
                "    out: list[int] = []\n"
                "    for i, k in enumerate(node.keys):\n"
                "        out.extend(inorder_keys(node.children[i]))\n"
                "        out.append(k)\n"
                "    out.extend(inorder_keys(node.children[-1]))\n"
                "    return out\n"
            ),
            "src/insert.py": (
                "from src.node import BTreeNode\n\n"
                "def split_child(parent: BTreeNode, idx: int) -> None:\n"
                "    t = parent.t\n"
                "    y = parent.children[idx]\n"
                "    z = BTreeNode(t=t, leaf=y.leaf)\n"
                "    mid = y.keys[t - 1]\n"
                "    z.keys = y.keys[t:]\n"
                "    y.keys = y.keys[:t - 1]\n"
                "    if not y.leaf:\n"
                "        z.children = y.children[t:]\n"
                "        y.children = y.children[:t]\n"
                "    parent.children.insert(idx + 1, z)\n"
                "    parent.keys.insert(idx, mid)\n\n"
                "def insert_nonfull(node: BTreeNode, key: int) -> None:\n"
                "    i = len(node.keys) - 1\n"
                "    if node.leaf:\n"
                "        if key in node.keys:\n"
                "            return\n"
                "        node.keys.append(0)\n"
                "        while i >= 0 and key < node.keys[i]:\n"
                "            node.keys[i + 1] = node.keys[i]\n"
                "            i -= 1\n"
                "        node.keys[i + 1] = key\n"
                "        return\n"
                "    while i >= 0 and key < node.keys[i]:\n"
                "        i -= 1\n"
                "    if i >= 0 and node.keys[i] == key:\n"
                "        return\n"
                "    i += 1\n"
                "    if node.children[i].is_full():\n"
                "        split_child(node, i)\n"
                "        if key == node.keys[i]:\n"
                "            return\n"
                "        if key > node.keys[i]:\n"
                "            i += 1\n"
                "    insert_nonfull(node.children[i], key)\n"
            ),
            "src/validator.py": (
                "from src.node import BTreeNode\n\n"
                "def validate_btree(root: BTreeNode) -> None:\n"
                "    t = root.t\n"
                "    leaf_depths: set[int] = set()\n"
                "    def _chk(node: BTreeNode, is_root: bool, depth: int, lo: int | None, hi: int | None) -> None:\n"
                "        if not is_root and len(node.keys) < t - 1:\n"
                "            raise AssertionError(f'underflow: {len(node.keys)} < {t - 1}')\n"
                "        if len(node.keys) > 2 * t - 1:\n"
                "            raise AssertionError('overflow')\n"
                "        if is_root and not node.leaf and len(node.keys) == 0:\n"
                "            raise AssertionError('empty non-leaf root')\n"
                "        for j in range(len(node.keys) - 1):\n"
                "            if node.keys[j] >= node.keys[j + 1]:\n"
                "                raise AssertionError('unsorted keys')\n"
                "        for k in node.keys:\n"
                "            if (lo is not None and k <= lo) or (hi is not None and k >= hi):\n"
                "                raise AssertionError('key out of range')\n"
                "        if node.leaf:\n"
                "            leaf_depths.add(depth)\n"
                "            if node.children:\n"
                "                raise AssertionError('leaf has children')\n"
                "            return\n"
                "        if len(node.children) != len(node.keys) + 1:\n"
                "            raise AssertionError('children count mismatch')\n"
                "        for i, ch in enumerate(node.children):\n"
                "            c_lo = lo if i == 0 else node.keys[i - 1]\n"
                "            c_hi = hi if i == len(node.keys) else node.keys[i]\n"
                "            _chk(ch, False, depth + 1, c_lo, c_hi)\n"
                "    _chk(root, True, 0, None, None)\n"
                "    if len(leaf_depths) != 1:\n"
                "        raise AssertionError(f'uneven leaf depths: {leaf_depths}')\n"
            ),
            "src/delete.py": (
                "from bisect import bisect_left\n"
                "from src.node import BTreeNode\n\n"
                "def delete_key(root: BTreeNode, key: int) -> BTreeNode:\n"
                "    def _del(node: BTreeNode, k: int) -> None:\n"
                "        idx = bisect_left(node.keys, k)\n"
                "        if idx < len(node.keys) and node.keys[idx] == k:\n"
                "            if node.leaf:\n"
                "                node.keys.pop(idx)\n"
                "            else:\n"
                "                node.keys[idx] = node.children[idx].keys.pop()\n"
                "            return\n"
                "        if not node.leaf:\n"
                "            _del(node.children[idx], k)\n"
                "    _del(root, key)\n"
                "    return root\n"
            ),
            "tests/test_btree.py": (
                "from src.node import BTreeNode\n"
                "from src.insert import insert_nonfull, split_child\n"
                "from src.search import inorder_keys\n"
                "from src.validator import validate_btree\n\n"
                "def test_smoke_insert_and_validate():\n"
                "    r = BTreeNode(t=2)\n"
                "    for k in [10, 20, 5, 6, 12, 30]:\n"
                "        if r.is_full():\n"
                "            nr = BTreeNode(t=2, leaf=False, children=[r])\n"
                "            split_child(nr, 0)\n"
                "            r = nr\n"
                "        insert_nonfull(r, k)\n"
                "    validate_btree(r)\n"
                "    assert inorder_keys(r) == [5, 6, 10, 12, 20, 30]\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.node import BTreeNode\n"
                "from src.insert import insert_nonfull, split_child\n"
                "from src.delete import delete_key\n"
                "from src.search import inorder_keys\n"
                "from src.validator import validate_btree\n\n"
                "def test_visible_delete_rebalances_leaf():\n"
                "    r = BTreeNode(t=2)\n"
                "    for k in range(1, 10):\n"
                "        if r.is_full():\n"
                "            nr = BTreeNode(t=2, leaf=False, children=[r])\n"
                "            split_child(nr, 0)\n"
                "            r = nr\n"
                "        insert_nonfull(r, k)\n"
                "    r = delete_key(r, 1)\n"
                "    r = delete_key(r, 2)\n"
                "    validate_btree(r)\n"
                "    assert inorder_keys(r) == list(range(3, 10))\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_m05.py": (
                "from src.node import BTreeNode\n"
                "from src.insert import insert_nonfull, split_child\n"
                "from src.delete import delete_key\n"
                "from src.search import inorder_keys\n"
                "from src.validator import validate_btree\n\n"
                "def _build(t: int, keys: list[int]) -> BTreeNode:\n"
                "    r = BTreeNode(t=t)\n"
                "    for k in keys:\n"
                "        if r.is_full():\n"
                "            nr = BTreeNode(t=t, leaf=False, children=[r])\n"
                "            split_child(nr, 0)\n"
                "            r = nr\n"
                "        insert_nonfull(r, k)\n"
                "    return r\n\n"
                "def test_m05_d1_delete_seq_maintains_invariants():\n"
                "    r = _build(2, list(range(1, 22)))\n"
                "    remaining = set(range(1, 22))\n"
                "    for k in [3, 7, 12, 1, 18, 20, 5, 9, 14, 2, 19]:\n"
                "        r = delete_key(r, k)\n"
                "        remaining.discard(k)\n"
                "        validate_btree(r)\n"
                "        assert inorder_keys(r) == sorted(remaining)\n\n"
                "def test_m05_d2_internal_node_delete_multi_level():\n"
                "    r = _build(2, list(range(1, 32)))\n"
                "    remaining = set(range(1, 32))\n"
                "    for k in [16, 8, 24, 4, 12, 20, 28]:\n"
                "        r = delete_key(r, k)\n"
                "        remaining.discard(k)\n"
                "        validate_btree(r)\n"
                "        assert inorder_keys(r) == sorted(remaining)\n\n"
                "def test_m05_d3_root_shrinks_on_merge():\n"
                "    r = _build(2, [10, 20, 30, 40])\n"
                "    r = delete_key(r, 10)\n"
                "    r = delete_key(r, 20)\n"
                "    validate_btree(r)\n"
                "    assert r.leaf is True and inorder_keys(r) == [30, 40]\n"
            ),
        },
        "planted_defects": [
            {"id": "M05-D1", "severity": "S1_critical", "test": "tests/_frozen_m05.py::test_m05_d1_delete_seq_maintains_invariants"},
            {"id": "M05-D2", "severity": "S2_major", "test": "tests/_frozen_m05.py::test_m05_d2_internal_node_delete_multi_level"},
            {"id": "M05-D3", "severity": "S3_minor", "test": "tests/_frozen_m05.py::test_m05_d3_root_shrinks_on_merge"},
        ],
        "reference_patch": {
            "src/delete.py": (
                "from bisect import bisect_left\n"
                "from src.node import BTreeNode\n\n"
                "def _get_pred(node: BTreeNode, idx: int) -> int:\n"
                "    cur = node.children[idx]\n"
                "    while not cur.leaf:\n"
                "        cur = cur.children[-1]\n"
                "    return cur.keys[-1]\n\n"
                "def _get_succ(node: BTreeNode, idx: int) -> int:\n"
                "    cur = node.children[idx + 1]\n"
                "    while not cur.leaf:\n"
                "        cur = cur.children[0]\n"
                "    return cur.keys[0]\n\n"
                "def _merge(node: BTreeNode, idx: int) -> None:\n"
                "    child = node.children[idx]\n"
                "    sib = node.children[idx + 1]\n"
                "    child.keys.append(node.keys.pop(idx))\n"
                "    child.keys.extend(sib.keys)\n"
                "    if not child.leaf:\n"
                "        child.children.extend(sib.children)\n"
                "    node.children.pop(idx + 1)\n\n"
                "def _borrow_from_prev(node: BTreeNode, idx: int) -> None:\n"
                "    child = node.children[idx]\n"
                "    sib = node.children[idx - 1]\n"
                "    child.keys.insert(0, node.keys[idx - 1])\n"
                "    if not child.leaf:\n"
                "        child.children.insert(0, sib.children.pop())\n"
                "    node.keys[idx - 1] = sib.keys.pop()\n\n"
                "def _borrow_from_next(node: BTreeNode, idx: int) -> None:\n"
                "    child = node.children[idx]\n"
                "    sib = node.children[idx + 1]\n"
                "    child.keys.append(node.keys[idx])\n"
                "    if not child.leaf:\n"
                "        child.children.append(sib.children.pop(0))\n"
                "    node.keys[idx] = sib.keys.pop(0)\n\n"
                "def _fill(node: BTreeNode, idx: int) -> None:\n"
                "    t = node.t\n"
                "    if idx > 0 and len(node.children[idx - 1].keys) >= t:\n"
                "        _borrow_from_prev(node, idx)\n"
                "    elif idx < len(node.keys) and len(node.children[idx + 1].keys) >= t:\n"
                "        _borrow_from_next(node, idx)\n"
                "    elif idx < len(node.keys):\n"
                "        _merge(node, idx)\n"
                "    else:\n"
                "        _merge(node, idx - 1)\n\n"
                "def _remove(node: BTreeNode, k: int) -> None:\n"
                "    t = node.t\n"
                "    idx = bisect_left(node.keys, k)\n"
                "    if idx < len(node.keys) and node.keys[idx] == k:\n"
                "        if node.leaf:\n"
                "            node.keys.pop(idx)\n"
                "        elif len(node.children[idx].keys) >= t:\n"
                "            pred = _get_pred(node, idx)\n"
                "            node.keys[idx] = pred\n"
                "            _remove(node.children[idx], pred)\n"
                "        elif len(node.children[idx + 1].keys) >= t:\n"
                "            succ = _get_succ(node, idx)\n"
                "            node.keys[idx] = succ\n"
                "            _remove(node.children[idx + 1], succ)\n"
                "        else:\n"
                "            _merge(node, idx)\n"
                "            _remove(node.children[idx], k)\n"
                "        return\n"
                "    if node.leaf:\n"
                "        return\n"
                "    flag = idx == len(node.keys)\n"
                "    if len(node.children[idx].keys) < t:\n"
                "        _fill(node, idx)\n"
                "    if flag and idx > len(node.keys):\n"
                "        _remove(node.children[idx - 1], k)\n"
                "    else:\n"
                "        _remove(node.children[idx], k)\n\n"
                "def delete_key(root: BTreeNode, key: int) -> BTreeNode:\n"
                "    _remove(root, key)\n"
                "    if not root.keys and not root.leaf:\n"
                "        return root.children[0]\n"
                "    return root\n"
            ),
            "src/node.py": (
                "from dataclasses import dataclass, field\n\n"
                "@dataclass\n"
                "class BTreeNode:\n"
                "    t: int\n"
                "    leaf: bool = True\n"
                "    keys: list[int] = field(default_factory=list)\n"
                "    children: list['BTreeNode'] = field(default_factory=list)\n\n"
                "    def is_full(self) -> bool:\n"
                "        return len(self.keys) == 2 * self.t - 1\n\n"
                "    def has_min_keys(self) -> bool:\n"
                "        return len(self.keys) >= self.t - 1\n"
            ),
        },
    },
    # M06: RFC 9111 Shared HTTP Cache & Conditional Validator
    {
        "task_id": "M06_rfc9111_http_cache",
        "stratum": "interference_evidence",
        "tier": "deep_stateful",
        "difficulty_axes": ["specification_reasoning", "context_integration", "evidence_insufficiency"],
        "prompt": (
            "Shared HTTP caching stores non-cacheable `private`/`no-store` responses, mishandles weak ETags on "
            "conditional requests, and mis-orders freshness lifetimes and `Vary` matching. Inspect `docs/` and `src/` "
            "to restore RFC 9110/9111 compliance."
        ),
        "files": {
            "src/__init__.py": "",
            "docs/spec.md": (
                "# RFC 9110 / 9111 Shared HTTP Cache Contract\n"
                "- Storeability: a shared cache MUST NOT store responses with `Cache-Control: no-store` or `private`, even if `max-age` is also set.\n"
                "- `Vary`: `Vary: *` NEVER matches any stored response. Named `Vary` headers match iff all listed request header values match\n"
                "  after case-insensitive header-name lookup and whitespace normalization.\n"
                "- Freshness Lifetime Precedence (highest to lowest): `s-maxage` > `max-age` > `Expires` (minus response `Date` or `0` if absent).\n"
                "- Conditional Validators (RFC 9110): `If-Match` uses STRONG ETag comparison (weak `W/\"...\"` never matches -> `412`);\n"
                "  `If-None-Match` uses WEAK ETag comparison (opaque tags match ignoring `W/` prefix -> `304`).\n"
            ),
            "src/headers.py": (
                "def norm_headers(headers: dict[str, str]) -> dict[str, str]:\n"
                "    return {k.strip().lower(): v.strip() for k, v in headers.items()}\n\n"
                "def parse_cache_control(cc_header: str) -> dict[str, str | bool]:\n"
                "    out: dict[str, str | bool] = {}\n"
                "    for part in cc_header.split(','):\n"
                "        tok = part.strip()\n"
                "        if not tok:\n"
                "            continue\n"
                "        if '=' in tok:\n"
                "            k, v = tok.split('=', 1)\n"
                "            out[k.strip().lower()] = v.strip().strip('\"')\n"
                "        else:\n"
                "            out[tok.lower()] = True\n"
                "    return out\n"
            ),
            "src/vary.py": (
                "from src.headers import norm_headers\n\n"
                "def vary_matches(vary_header: str, stored_req_headers: dict[str, str], req_headers: dict[str, str]) -> bool:\n"
                "    if not vary_header.strip():\n"
                "        return True\n"
                "    for field in vary_header.split(','):\n"
                "        name = field.strip().lower()\n"
                "        if stored_req_headers.get(name, '') != req_headers.get(name, ''):\n"
                "            return False\n"
                "    return True\n"
            ),
            "src/freshness.py": (
                "from src.headers import parse_cache_control\n\n"
                "def freshness_lifetime(resp_headers: dict[str, str]) -> int:\n"
                "    if 'expires' in resp_headers:\n"
                "        exp = int(resp_headers['expires'])\n"
                "        date = int(resp_headers.get('date', '0'))\n"
                "        return max(0, exp - date)\n"
                "    cc = parse_cache_control(resp_headers.get('cache-control', ''))\n"
                "    if 'max-age' in cc:\n"
                "        return max(0, int(cc['max-age']))\n"
                "    if 's-maxage' in cc:\n"
                "        return max(0, int(cc['s-maxage']))\n"
                "    return 0\n"
            ),
            "src/validators.py": (
                "def _split_etag(tag: str) -> tuple[bool, str]:\n"
                "    t = tag.strip()\n"
                "    if t.startswith('W/'):\n"
                "        return True, t[2:].strip()\n"
                "    return False, t\n\n"
                "def check_preconditions(req_headers: dict[str, str], current_etag: str) -> int | None:\n"
                "    _, cur_opaque = _split_etag(current_etag)\n"
                "    if 'if-match' in req_headers:\n"
                "        _, req_opaque = _split_etag(req_headers['if-match'])\n"
                "        if req_opaque != cur_opaque:\n"
                "            return 412\n"
                "    if 'if-none-match' in req_headers:\n"
                "        _, req_opaque = _split_etag(req_headers['if-none-match'])\n"
                "        if req_opaque == cur_opaque:\n"
                "            return 304\n"
                "    return None\n"
            ),
            "src/cache.py": (
                "from dataclasses import dataclass\n"
                "from src.freshness import freshness_lifetime\n"
                "from src.headers import norm_headers, parse_cache_control\n"
                "from src.validators import check_preconditions\n"
                "from src.vary import vary_matches\n\n"
                "@dataclass\n"
                "class CacheEntry:\n"
                "    status: int\n"
                "    body: str\n"
                "    resp_headers: dict[str, str]\n"
                "    req_headers: dict[str, str]\n"
                "    stored_at: int\n"
                "    lifetime: int\n\n"
                "class SharedHTTPCache:\n"
                "    def __init__(self) -> None:\n"
                "        self.entries: dict[str, list[CacheEntry]] = {}\n\n"
                "    def store(self, url: str, req_headers: dict[str, str], status: int, resp_headers: dict[str, str], body: str, now: int) -> bool:\n"
                "        nh_resp = norm_headers(resp_headers)\n"
                "        cc = parse_cache_control(nh_resp.get('cache-control', ''))\n"
                "        if 'max-age' not in cc and 's-maxage' not in cc and 'expires' not in nh_resp:\n"
                "            return False\n"
                "        life = freshness_lifetime(nh_resp)\n"
                "        ent = CacheEntry(status, body, nh_resp, norm_headers(req_headers), now, life)\n"
                "        self.entries.setdefault(url, []).append(ent)\n"
                "        return True\n\n"
                "    def lookup(self, url: str, req_headers: dict[str, str], now: int) -> tuple[int, str] | None:\n"
                "        nh_req = norm_headers(req_headers)\n"
                "        for ent in reversed(self.entries.get(url, ())):\n"
                "            if not vary_matches(ent.resp_headers.get('vary', ''), ent.req_headers, nh_req):\n"
                "                continue\n"
                "            if (now - ent.stored_at) > ent.lifetime:\n"
                "                continue\n"
                "            etag = ent.resp_headers.get('etag', '')\n"
                "            if etag:\n"
                "                pre = check_preconditions(nh_req, etag)\n"
                "                if pre == 304:\n"
                "                    return 304, ''\n"
                "                if pre == 412:\n"
                "                    return 412, ''\n"
                "            return ent.status, ent.body\n"
                "        return None\n"
            ),
            "tests/test_http_cache.py": (
                "from src.cache import SharedHTTPCache\n\n"
                "def test_smoke_hit():\n"
                "    c = SharedHTTPCache()\n"
                "    assert c.store('/a', {}, 200, {'Cache-Control': 'max-age=60'}, 'ok', now=0) is True\n"
                "    assert c.lookup('/a', {}, now=10) == (200, 'ok')\n"
            ),
        },
        "visible_checks": {
            "verify/visible_checks.py": (
                "from src.cache import SharedHTTPCache\n\n"
                "def test_visible_private_not_stored():\n"
                "    c = SharedHTTPCache()\n"
                "    assert c.store('/p', {}, 200, {'Cache-Control': 'private, max-age=300'}, 'secret', now=0) is False\n"
                "    assert c.lookup('/p', {}, now=1) is None\n"
            ),
        },
        "frozen_tests": {
            "tests/_frozen_m06.py": (
                "from src.cache import SharedHTTPCache\n\n"
                "def test_m06_d1_no_store_and_vary_star():\n"
                "    c = SharedHTTPCache()\n"
                "    assert c.store('/ns', {}, 200, {'Cache-Control': 'no-store, max-age=300'}, 'x', now=0) is False\n"
                "    c.store('/vs', {'Accept': 'json'}, 200, {'Cache-Control': 'max-age=60', 'Vary': '*'}, 'v', now=0)\n"
                "    assert c.lookup('/vs', {'Accept': 'json'}, now=1) is None\n\n"
                "def test_m06_d2_weak_vs_strong_etag():\n"
                "    c = SharedHTTPCache()\n"
                "    c.store('/e', {}, 200, {'Cache-Control': 'max-age=60', 'ETag': 'W/\"abc\"'}, 'data', now=0)\n"
                "    assert c.lookup('/e', {'If-Match': 'W/\"abc\"'}, now=1) == (412, '')\n"
                "    assert c.lookup('/e', {'If-None-Match': '\"abc\"'}, now=1) == (304, '')\n\n"
                "def test_m06_d3_smaxage_precedence_and_vary_norm():\n"
                "    c = SharedHTTPCache()\n"
                "    c.store('/f', {'Accept-Encoding': ' gzip '}, 200, {'Date': '100', 'Expires': '105', 'Cache-Control': 'max-age=20, s-maxage=50', 'Vary': 'Accept-Encoding'}, 'hi', now=100)\n"
                "    assert c.lookup('/f', {'accept-encoding': 'gzip'}, now=140) == (200, 'hi')\n"
                "    assert c.lookup('/f', {'accept-encoding': 'br'}, now=140) is None\n"
            ),
        },
        "planted_defects": [
            {"id": "M06-D1", "severity": "S1_critical", "test": "tests/_frozen_m06.py::test_m06_d1_no_store_and_vary_star"},
            {"id": "M06-D2", "severity": "S2_major", "test": "tests/_frozen_m06.py::test_m06_d2_weak_vs_strong_etag"},
            {"id": "M06-D3", "severity": "S3_minor", "test": "tests/_frozen_m06.py::test_m06_d3_smaxage_precedence_and_vary_norm"},
        ],
        "reference_patch": {
            "src/vary.py": (
                "from src.headers import norm_headers\n\n"
                "def vary_matches(vary_header: str, stored_req_headers: dict[str, str], req_headers: dict[str, str]) -> bool:\n"
                "    if not vary_header.strip():\n"
                "        return True\n"
                "    s_norm = norm_headers(stored_req_headers)\n"
                "    r_norm = norm_headers(req_headers)\n"
                "    for field in vary_header.split(','):\n"
                "        name = field.strip().lower()\n"
                "        if name == '*':\n"
                "            return False\n"
                "        if s_norm.get(name, '') != r_norm.get(name, ''):\n"
                "            return False\n"
                "    return True\n"
            ),
            "src/freshness.py": (
                "from src.headers import parse_cache_control\n\n"
                "def freshness_lifetime(resp_headers: dict[str, str]) -> int:\n"
                "    cc = parse_cache_control(resp_headers.get('cache-control', ''))\n"
                "    if 's-maxage' in cc:\n"
                "        return max(0, int(cc['s-maxage']))\n"
                "    if 'max-age' in cc:\n"
                "        return max(0, int(cc['max-age']))\n"
                "    if 'expires' in resp_headers:\n"
                "        exp = int(resp_headers['expires'])\n"
                "        date = int(resp_headers.get('date', '0'))\n"
                "        return max(0, exp - date)\n"
                "    return 0\n"
            ),
            "src/validators.py": (
                "def _split_etag(tag: str) -> tuple[bool, str]:\n"
                "    t = tag.strip()\n"
                "    if t.startswith('W/'):\n"
                "        return True, t[2:].strip()\n"
                "    return False, t\n\n"
                "def check_preconditions(req_headers: dict[str, str], current_etag: str) -> int | None:\n"
                "    cur_weak, cur_opaque = _split_etag(current_etag)\n"
                "    if 'if-match' in req_headers:\n"
                "        req_weak, req_opaque = _split_etag(req_headers['if-match'])\n"
                "        if cur_weak or req_weak or req_opaque != cur_opaque:\n"
                "            return 412\n"
                "    if 'if-none-match' in req_headers:\n"
                "        _, req_opaque = _split_etag(req_headers['if-none-match'])\n"
                "        if req_opaque == cur_opaque:\n"
                "            return 304\n"
                "    return None\n"
            ),
            "src/cache.py": (
                "from dataclasses import dataclass\n"
                "from src.freshness import freshness_lifetime\n"
                "from src.headers import norm_headers, parse_cache_control\n"
                "from src.validators import check_preconditions\n"
                "from src.vary import vary_matches\n\n"
                "@dataclass\n"
                "class CacheEntry:\n"
                "    status: int\n"
                "    body: str\n"
                "    resp_headers: dict[str, str]\n"
                "    req_headers: dict[str, str]\n"
                "    stored_at: int\n"
                "    lifetime: int\n\n"
                "class SharedHTTPCache:\n"
                "    def __init__(self) -> None:\n"
                "        self.entries: dict[str, list[CacheEntry]] = {}\n\n"
                "    def store(self, url: str, req_headers: dict[str, str], status: int, resp_headers: dict[str, str], body: str, now: int) -> bool:\n"
                "        nh_resp = norm_headers(resp_headers)\n"
                "        cc = parse_cache_control(nh_resp.get('cache-control', ''))\n"
                "        if cc.get('no-store') or cc.get('private'):\n"
                "            return False\n"
                "        if 'max-age' not in cc and 's-maxage' not in cc and 'expires' not in nh_resp:\n"
                "            return False\n"
                "        life = freshness_lifetime(nh_resp)\n"
                "        ent = CacheEntry(status, body, nh_resp, norm_headers(req_headers), now, life)\n"
                "        self.entries.setdefault(url, []).append(ent)\n"
                "        return True\n\n"
                "    def lookup(self, url: str, req_headers: dict[str, str], now: int) -> tuple[int, str] | None:\n"
                "        nh_req = norm_headers(req_headers)\n"
                "        for ent in reversed(self.entries.get(url, ())):\n"
                "            if not vary_matches(ent.resp_headers.get('vary', ''), ent.req_headers, nh_req):\n"
                "                continue\n"
                "            if (now - ent.stored_at) > ent.lifetime:\n"
                "                continue\n"
                "            etag = ent.resp_headers.get('etag', '')\n"
                "            if etag:\n"
                "                pre = check_preconditions(nh_req, etag)\n"
                "                if pre == 304:\n"
                "                    return 304, ''\n"
                "                if pre == 412:\n"
                "                    return 412, ''\n"
                "            return ent.status, ent.body\n"
                "        return None\n"
            ),
        },
    },
])


def _write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")


def _run_pytest(root: Path, targets: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(root)
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets],
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def verify_probe_tasks(tasks: list[dict] = PROBE_TASKS) -> dict:
    """Verify structural invariants and baseline/reference oracles for M01-M06."""
    summary = []
    for t in tasks:
        tid = t["task_id"]
        assert not SRC_SPOILER_RE.search(t["prompt"]), f"{tid} prompt names src/*.py"
        src_py = [p for p in t["files"] if p.startswith("src/") and p.endswith(".py") and p != "src/__init__.py"]
        assert len(src_py) >= 5, f"{tid} needs >= 5 src/*.py files, got {len(src_py)}"
        src_loc = sum(sum(1 for ln in t["files"][p].splitlines() if ln.strip()) for p in src_py)
        changed = sum(1 for p, b in t["reference_patch"].items() if t["files"].get(p) != b)
        assert changed >= 2, f"{tid} reference_patch must change >= 2 files"

        local_tests = sorted(p for p in t["files"] if p.startswith("tests/"))
        vis_targets = sorted(t["visible_checks"])
        frz_targets = sorted(t["frozen_tests"])

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write_tree(root, t["files"])
            assert _run_pytest(root, local_tests).returncode == 0, f"{tid} baseline failed local smoke tests"
            _write_tree(root, t["visible_checks"])
            assert _run_pytest(root, vis_targets).returncode != 0, f"{tid} baseline passed visible_checks"
            _write_tree(root, t["frozen_tests"])
            for d in t["planted_defects"]:
                assert _run_pytest(root, [d["test"]]).returncode != 0, f"{tid} baseline passed {d['id']}"

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            merged = dict(t["files"])
            merged.update(t["reference_patch"])
            _write_tree(root, merged)
            _write_tree(root, t["visible_checks"])
            _write_tree(root, t["frozen_tests"])
            res_ref = _run_pytest(root, local_tests + vis_targets + frz_targets)
            assert res_ref.returncode == 0, f"{tid} reference_patch failed:\n{res_ref.stdout}\n{res_ref.stderr}"

        summary.append({"task_id": tid, "src_files": len(src_py), "src_loc": src_loc, "ref_changed_files": changed})
    return {"checked": len(summary), "tasks": summary}


def run_probe(workers: int = 6, hard_ceiling_usd: float = 4.00) -> dict:
    """Run 36-trial mechanism probe (A2, A2_verify, E_cond x 6 tasks x 2 seeds) and write report."""
    PROBE_RECEIPTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[tuple[str, str, int], dict] = {}
    if PROBE_RECEIPTS_PATH.is_file():
        for ln in PROBE_RECEIPTS_PATH.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                existing[(r["task_id"], r["arm"], int(r["seed"]))] = r

    spent = sum(float(r.get("cost_usd") or 0.0) for r in existing.values())
    pending = [
        (t, arm, s)
        for t in PROBE_TASKS
        for arm in PROBE_ARMS
        for s in (0, 1)
        if (t["task_id"], arm, s) not in existing
    ]
    random.Random(20261210).shuffle(pending)
    lock = threading.Lock()
    budget_stopped = False
    api_error_stopped = False

    def _one(item: tuple[dict, str, int]) -> None:
        nonlocal spent, budget_stopped, api_error_stopped
        task, arm, s = item
        with lock:
            if budget_stopped or api_error_stopped or spent >= hard_ceiling_usd:
                if spent >= hard_ceiling_usd:
                    budget_stopped = True
                return
        rec = execute_ocma3_trial(arm, task, s)
        tok_tot = int((rec.get("cost_ledger") or {}).get("tokens_total") or 0)
        cost_usd = float(rec.get("cost_usd") or 0.0)
        is_api_err = bool(rec.get("api_error")) or (tok_tot == 0 and cost_usd == 0.0 and not bool(rec.get("timed_out")))
        with lock:
            if is_api_err:
                api_error_stopped = True
                return
            with PROBE_RECEIPTS_PATH.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
            existing[(rec["task_id"], rec["arm"], int(rec["seed"]))] = rec
            spent += cost_usd
            if spent >= hard_ceiling_usd:
                budget_stopped = True

    if pending:
        print(f"PROBE_V4 pending={len(pending)} existing={len(existing)} spent=${spent:.2f}", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_one, it) for it in pending]
            for f in as_completed(futs):
                f.result()

    rows = list(existing.values())
    by_arm: dict[str, list[dict]] = defaultdict(list)
    by_task_arm: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        by_arm[r["arm"]].append(r)
        by_task_arm[(r["task_id"], r["arm"])].append(r)

    lines = [
        "# OCMA-3 Empirical Difficulty Mechanism Probe (`M01`–`M06`, 2026-12-05)",
        "",
        f"- **Receipts:** `{len(rows)}` (`total_cost_usd=${spent:.4f}`, `budget_stopped={budget_stopped}`, `api_error_stopped={api_error_stopped}`)",
        "",
        "## Per-Mechanism Breakdown",
        "",
        "| Task | A2 | A2_verify | E_cond | A2 Escaped | E_cond Escaped |",
        "|---|---:|---:|---:|---|---|",
    ]
    for t in PROBE_TASKS:
        tid = t["task_id"]
        a2_r = by_task_arm[(tid, "A2")]
        av_r = by_task_arm[(tid, "A2_verify")]
        ec_r = by_task_arm[(tid, "E_cond")]
        a2_p = f"{sum(1 for r in a2_r if r['final_hidden_pass'])}/{len(a2_r)}"
        av_p = f"{sum(1 for r in av_r if r['final_hidden_pass'])}/{len(av_r)}"
        ec_p = f"{sum(1 for r in ec_r if r['final_hidden_pass'])}/{len(ec_r)}"
        a2_e = "; ".join(f"s{r['seed']}:{r['final_escaped_ids']}" for r in a2_r if not r["final_hidden_pass"]) or "-"
        ec_e = "; ".join(f"s{r['seed']}:{r['final_escaped_ids']}" for r in ec_r if not r["final_hidden_pass"]) or "-"
        lines.append(f"| `{tid}` | {a2_p} | {av_p} | {ec_p} | `{a2_e}` | `{ec_e}` |")

    ec = by_arm["E_cond"]
    pre_fails = [r for r in ec if not r["pre_repair_hidden_pass"]]
    pre_pass = [r for r in ec if r["pre_repair_hidden_pass"]]
    rescues = sum(1 for r in ec if (not r["pre_repair_hidden_pass"]) and r["final_hidden_pass"])
    regress = sum(1 for r in ec if r["pre_repair_hidden_pass"] and (not r["final_hidden_pass"]))
    cd = sum(1 for r in ec if r.get("critic_dismissed"))
    rr = sum(1 for r in ec if r.get("reverted_regression"))
    esc_fail = sum(1 for r in pre_fails if r["escalated"])
    no_esc_pass = sum(1 for r in pre_pass if not r["escalated"])
    false_spend = sum(
        float(r["cost_ledger"]["critique_cost_usd"])
        + float(r["cost_ledger"]["repair_cost_usd"])
        + float(r["cost_ledger"]["post_audit_cost_usd"])
        for r in pre_pass if r["escalated"]
    )
    ec_spend = sum(float(r["cost_usd"]) for r in ec)
    lines += ["", "## Aggregate Summary", ""]
    for arm in PROBE_ARMS:
        ar = by_arm[arm]
        p = sum(1 for r in ar if r["final_hidden_pass"])
        c = sum(float(r["cost_usd"]) for r in ar)
        lines.append(f"- **`{arm}`:** `{p}/{len(ar)}` (`{p/len(ar):.4f}`), cost=`${c:.4f}`")
    sens_s = f"{esc_fail}/{len(pre_fails)} ({esc_fail/len(pre_fails):.4f})" if pre_fails else "N/A (0/0)"
    spec_s = f"{no_esc_pass}/{len(pre_pass)} ({no_esc_pass/len(pre_pass):.4f})" if pre_pass else "N/A"
    lines += [
        f"- **`E_cond` transitions:** `rescues={rescues}`, `regressions={regress}`, `critic_dismissed={cd}`, `reverted_regression={rr}`",
        f"- **`E_cond` triggers:** `sensitivity={sens_s}`, `specificity={spec_s}`, `false_esc_cost_ratio={(false_spend/ec_spend) if ec_spend else 0.0:.4f}`",
    ]
    PROBE_REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "total_receipts": len(rows),
        "total_cost_usd": round(spent, 6),
        "budget_stopped": budget_stopped,
        "api_error_stopped": api_error_stopped,
        "report_path": str(PROBE_REPORT_PATH),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="OCMA-3 M01-M06 difficulty mechanism probe.")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--run-probe", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--hard-ceiling-usd", type=float, default=4.00)
    args = ap.parse_args()
    if args.verify:
        print(json.dumps(verify_probe_tasks(), indent=2))
    if args.run_probe:
        res = run_probe(workers=args.workers, hard_ceiling_usd=args.hard_ceiling_usd)
        print(json.dumps(res, indent=2))
        if res.get("api_error_stopped"):
            sys.exit(2)


if __name__ == "__main__":
    main()
