from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import re

import numpy as np
from scipy import integrate, optimize, stats
import sympy as sp

from Main_files.utilities.utils import ExpressionEvaluator


# ── 1. Exact Actuarial & Quantitative Distribution Object ────────────────────

@dataclass
class StochasticDist:
    """
    A live probability distribution inside a cell.
    • Exact analytical moments (E[X], Var(X)) via SymPy Rationals.
    • Vectorized CDF, Survival Function S(x), Quantiles, TVaR, and Stop-Loss via SciPy.
    • Supports parametric families, Gaussian Mixture Models (~GMM), and derived empirical cells.
    """
    kind: str
    params: tuple[float, ...] = ()
    _samples: np.ndarray | None = field(default=None, repr=False)
    exact_mean: sp.Expr | None = None
    exact_var: sp.Expr | None = None
    seed: int | None = None
    fit_meta: dict = field(default_factory=dict)

    def __post_init__(self):
        kind_clean = self.kind.strip().lower()

        if kind_clean == "empirical":
            if self._samples is None:
                raise ValueError("Empirical distribution requires a sample array.")
            if self.exact_mean is None:
                self.exact_mean = sp.Float(float(np.mean(self._samples)))
            if self.exact_var is None:
                self.exact_var = sp.Float(float(np.var(self._samples)))
            return

        p_rat = tuple(sp.Rational(str(p)) for p in self.params)

        match (kind_clean, p_rat):
            # ── Discrete Distributions ──
            case ("bernoulli" | "bern", (p,)):
                self.exact_mean = p
                self.exact_var = p * (1 - p)

            case ("binomial" | "bi", (n, p)):
                self.exact_mean = n * p
                self.exact_var = n * p * (1 - p)

            case ("geometric" | "geo", (p,)):
                self.exact_mean = 1 / p
                self.exact_var = (1 - p) / (p ** 2)

            case ("negbinomial" | "negative_binomial" | "nb", (r, p)):
                self.exact_mean = r / p
                self.exact_var = r * (1 - p) / (p ** 2)

            case ("poisson" | "poi", (lam,)):
                self.exact_mean = lam
                self.exact_var = lam

            # ── Continuous Distributions ──
            case ("uniform" | "u", (a, b)):
                self.exact_mean = (a + b) / 2
                self.exact_var = ((b - a) ** 2) / 12

            case ("normal" | "n", (mu, sigma)):
                self.exact_mean = mu
                self.exact_var = sigma ** 2

            case ("lognormal" | "ln", (mu, sigma)):
                self.exact_mean = sp.exp(mu + (sigma ** 2) / 2)
                self.exact_var = (sp.exp(sigma ** 2) - 1) * sp.exp(2 * mu + sigma ** 2)

            case ("exponential" | "exp", (lam,)):
                self.exact_mean = 1 / lam
                self.exact_var = 1 / (lam ** 2)

            case ("gamma" | "gam", (alpha, lam)):
                self.exact_mean = alpha / lam
                self.exact_var = alpha / (lam ** 2)

            case ("weibull" | "wei", (k, lam)):
                self.exact_mean = lam * sp.gamma(1 + 1 / k)
                self.exact_var = (lam ** 2) * (
                    sp.gamma(1 + 2 / k) - (sp.gamma(1 + 1 / k)) ** 2
                )

            case ("beta", (alpha, beta)):
                self.exact_mean = alpha / (alpha + beta)
                self.exact_var = (alpha * beta) / (
                    ((alpha + beta) ** 2) * (alpha + beta + 1)
                )

            case ("pareto" | "par", (alpha, xm)):
                self.exact_mean = (alpha * xm) / (alpha - 1) if alpha > 1 else sp.oo
                self.exact_var = (
                    ((xm ** 2) * alpha) / (((alpha - 1) ** 2) * (alpha - 2))
                    if alpha > 2
                    else sp.oo
                )

            # ── Gaussian Mixture Model: ~GMM(w1, mu1, sig1, w2, mu2, sig2, ...) ──
            case ("gmm", triplets) if len(triplets) >= 3 and len(triplets) % 3 == 0:
                K = len(triplets) // 3
                weights = [triplets[3 * k] for k in range(K)]
                mus = [triplets[3 * k + 1] for k in range(K)]
                sigmas = [triplets[3 * k + 2] for k in range(K)]
                w_sum = sum(weights)
                norm_w = [w / w_sum for w in weights]

                self.exact_mean = sum(w * m for w, m in zip(norm_w, mus))
                second_moment = sum(
                    w * (s ** 2 + m ** 2) for w, m, s in zip(norm_w, mus, sigmas)
                )
                self.exact_var = second_moment - (self.exact_mean ** 2)

            case _:
                raise ValueError(
                    f"Unsupported distribution or parameter count: {self.kind}{self.params}"
                )

    @property
    def mean(self) -> float:
        return float(self.exact_mean.evalf())

    @property
    def var(self) -> float:
        return float(self.exact_var.evalf())

    @property
    def std(self) -> float:
        return float(sp.sqrt(self.exact_var).evalf())

    @property
    def _is_discrete(self) -> bool:
        return self.kind.strip().lower() in {
            "bernoulli", "bern", "binomial", "bi", "geometric", "geo",
            "negbinomial", "negative_binomial", "nb", "poisson", "poi",
        }

    def _scipy_dist(self):
        p = [float(x) for x in self.params]
        match self.kind.strip().lower():
            case "bernoulli" | "bern":
                return stats.bernoulli(p[0])
            case "binomial" | "bi":
                return stats.binom(int(p[0]), p[1])
            case "geometric" | "geo":
                return stats.geom(p[0])
            case "negbinomial" | "negative_binomial" | "nb":
                return stats.nbinom(p[0], p[1], loc=p[0])
            case "poisson" | "poi":
                return stats.poisson(p[0])
            case "uniform" | "u":
                return stats.uniform(loc=p[0], scale=p[1] - p[0])
            case "normal" | "n":
                return stats.norm(loc=p[0], scale=p[1])
            case "lognormal" | "ln":
                return stats.lognorm(s=p[1], scale=np.exp(p[0]))
            case "exponential" | "exp":
                return stats.expon(scale=1.0 / p[0])
            case "gamma" | "gam":
                return stats.gamma(a=p[0], scale=1.0 / p[1])
            case "weibull" | "wei":
                return stats.weibull_min(c=p[0], scale=p[1])
            case "beta":
                return stats.beta(a=p[0], b=p[1])
            case "pareto" | "par":
                return stats.pareto(b=p[0], scale=p[1])
            case _:
                return None

    def sample(self, n_sims: int = 50_000) -> np.ndarray:
        """Caches address-salted Monte Carlo draws so independent roots stay uncorrelated."""
        if self._samples is not None and len(self._samples) == n_sims:
            return self._samples

        rng = np.random.default_rng(self.seed)
        kind_clean = self.kind.strip().lower()

        if kind_clean == "gmm":
            p = [float(x) for x in self.params]
            K = len(p) // 3
            weights = np.array([p[3 * k] for k in range(K)], dtype=float)
            weights /= weights.sum()
            mus = [p[3 * k + 1] for k in range(K)]
            sigmas = [p[3 * k + 2] for k in range(K)]
            regimes = rng.choice(K, size=n_sims, p=weights)
            draws = np.empty(n_sims, dtype=float)
            for k in range(K):
                mask = regimes == k
                draws[mask] = rng.normal(mus[k], sigmas[k], size=mask.sum())
            self._samples = draws
            return self._samples

        dist = self._scipy_dist()
        if dist is not None:
            self._samples = np.asarray(dist.rvs(size=n_sims, random_state=rng), dtype=float)
            return self._samples

        raise ValueError(f"Cannot sample distribution kind: {self.kind}")

    def cdf(self, x: float | np.ndarray) -> float | np.ndarray:
        """Vectorized F(x) = P(X <= x) — works for both scalars and kstest arrays."""
        is_scalar = np.ndim(x) == 0
        arr = np.asarray(x, dtype=float)
        kind_clean = self.kind.strip().lower()

        match kind_clean:
            case "empirical":
                s = np.sort(self._samples)
                res = np.searchsorted(s, arr, side="right") / len(s)
            case "gmm":
                p = [float(v) for v in self.params]
                K = len(p) // 3
                w_sum = sum(p[3 * k] for k in range(K))
                res = sum(
                    (p[3 * k] / w_sum)
                    * stats.norm.cdf(arr, loc=p[3 * k + 1], scale=p[3 * k + 2])
                    for k in range(K)
                )
            case _:
                res = self._scipy_dist().cdf(arr)

        return float(res) if is_scalar else np.asarray(res, dtype=float)

    def sf(self, x: float | np.ndarray) -> float | np.ndarray:
        """Vectorized Survival Function S(x) = P(X > x) without float cancellation."""
        is_scalar = np.ndim(x) == 0
        arr = np.asarray(x, dtype=float)
        kind_clean = self.kind.strip().lower()

        match kind_clean:
            case "empirical":
                s = np.sort(self._samples)
                res = 1.0 - (np.searchsorted(s, arr, side="right") / len(s))
            case "gmm":
                p = [float(v) for v in self.params]
                K = len(p) // 3
                w_sum = sum(p[3 * k] for k in range(K))
                res = sum(
                    (p[3 * k] / w_sum)
                    * stats.norm.sf(arr, loc=p[3 * k + 1], scale=p[3 * k + 2])
                    for k in range(K)
                )
            case _:
                res = self._scipy_dist().sf(arr)

        return float(res) if is_scalar else np.asarray(res, dtype=float)

    def quantile(self, q: float) -> float:
        """Inverse CDF (Value-at-Risk at confidence level q)."""
        qf = float(q)
        kind_clean = self.kind.strip().lower()
        match kind_clean:
            case "empirical":
                return float(np.quantile(self.sample(), qf))
            case "gmm":
                p = [float(v) for v in self.params]
                K = len(p) // 3
                mus = [p[3 * k + 1] for k in range(K)]
                sigs = [p[3 * k + 2] for k in range(K)]
                lo = min(m - 12.0 * s for m, s in zip(mus, sigs))
                hi = max(m + 12.0 * s for m, s in zip(mus, sigs))
                return float(optimize.brentq(lambda t: float(self.cdf(t)) - qf, lo, hi, xtol=1e-12))
            case _:
                return float(self._scipy_dist().ppf(qf))

    def tvar(self, q: float) -> float:
        """Tail Value-at-Risk (Expected Shortfall): VaR_q + (1 / (1 - q)) * ∫_{VaR_q}^∞ S(x) dx."""
        qf = float(q)
        if self.kind.strip().lower() == "empirical" or self._is_discrete:
            samples = self.sample()
            var_q = float(np.quantile(samples, qf))
            tail = samples[samples >= var_q]
            return float(np.mean(tail)) if len(tail) > 0 else var_q

        var_q = self.quantile(qf)
        tail_int, _ = integrate.quad(lambda t: float(self.sf(t)), var_q, np.inf)
        return float(var_q + tail_int / (1.0 - qf))

    def stop_loss(self, deductible: float, limit: float = np.inf) -> float:
        """Expected layer payout E[min(max(X - d, 0), L)] = ∫_d^{d+L} S(x) dx."""
        d = float(deductible)
        lim = float(limit)
        if self.kind.strip().lower() == "empirical" or self._is_discrete:
            samples = self.sample()
            return float(np.mean(np.minimum(np.maximum(samples - d, 0.0), lim)))

        upper = np.inf if np.isinf(lim) else d + lim
        val, _ = integrate.quad(lambda t: float(self.sf(t)), d, upper)
        return float(val)


# ── 2. CellNode (Dual Rounding + Symbolic Root Cache) ────────────────────────

@dataclass
class CellNode:
    address: str
    raw_input: str = ""
    visual_dp: int | None = 4
    core_dp: int | None = None

    symbol: sp.Symbol = field(init=False)
    expr: sp.Expr | StochasticDist | str | None = None
    root_expr: sp.Expr | None = None
    range_map: dict[str, list[str]] = field(default_factory=dict)
    cached_value: sp.Expr | StochasticDist | str | None = None
    error: str | None = None
    pinned_hud: bool = False

    upstream: set[str] = field(default_factory=set)
    downstream: set[str] = field(default_factory=set)

    def __post_init__(self):
        self.symbol = sp.Symbol(self.address)

    def apply_core_rounding(self, raw_val: sp.Expr | StochasticDist | str | None):
        match (self.core_dp, raw_val):
            case (None, _):
                self.cached_value = raw_val
            case (int() as dp, sp.Expr() as sym_val) if sym_val.is_number:
                quantizer = Decimal("10") ** (-dp)
                exact_dec = Decimal(str(sym_val.evalf(30))).quantize(
                    quantizer, rounding=ROUND_HALF_UP
                )
                self.cached_value = sp.Rational(str(exact_dec))
            case _:
                self.cached_value = raw_val

    def display_text(self) -> str:
        match (self.error, self.cached_value, self.visual_dp):
            case (str() as err, _, _):
                return f"#ERR: {err}"
            case (None, None, _):
                return ""
            case (None, StochasticDist() as dist, int() as dp):
                return f"~ {dist.mean:,.{dp}f} (±{dist.std:,.{dp}f})"
            case (None, StochasticDist() as dist, None):
                return f"~ {dist.mean} (±{dist.std})"
            case (None, sp.Expr() as sym_val, int() as dp) if sym_val.is_number:
                return f"{float(sym_val.evalf()):,.{dp}f}"
            case (None, sp.Expr() as sym_val, None) if sym_val.is_number:
                return str(sym_val.evalf(16)).rstrip("0").rstrip(".")
            case (None, other, _):
                return str(other)


# ── 3. Range Encoding, Statistical Fitters & Column Modifier Stack ───────────

_DIST_PATTERN = re.compile(r"^~\s*([a-zA-Z_]+)\((.*)\)$")
_CELL_ADDR_PATTERN = re.compile(r"^[A-Z]+[1-9][0-9]*$")
_RANGE_RE = re.compile(r"\b([A-Za-z]+[1-9]\d*):([A-Za-z]+[1-9]\d*)\b")


def col_to_idx(col: str) -> int:
    n = 0
    for ch in col.upper():
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n - 1


def idx_to_col(idx: int) -> str:
    s = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        s = chr(ord("A") + rem) + s
    return s


def expand_range(a1: str, a2: str) -> list[str]:
    m1 = re.match(r"^([A-Za-z]+)([1-9]\d*)$", a1)
    m2 = re.match(r"^([A-Za-z]+)([1-9]\d*)$", a2)
    c1, r1 = col_to_idx(m1.group(1)), int(m1.group(2))
    c2, r2 = col_to_idx(m2.group(1)), int(m2.group(2))
    return [
        f"{idx_to_col(c)}{r}"
        for r in range(min(r1, r2), max(r1, r2) + 1)
        for c in range(min(c1, c2), max(c1, c2) + 1)
    ]


def encode_ranges_for_sympy(formula: str) -> tuple[str, dict[str, list[str]]]:
    """Rewrites A1:A50 -> __RNG_A1_A50__ so ':' never breaks SymPy syntax."""
    range_map: dict[str, list[str]] = {}

    def _repl(m: re.Match) -> str:
        a1, a2 = m.group(1).upper(), m.group(2).upper()
        tok = f"__RNG_{a1}_{a2}__"
        range_map[tok] = expand_range(a1, a2)
        return tok

    return _RANGE_RE.sub(_repl, formula), range_map


def fit_gmm_1d(data: np.ndarray, k: int = 2, max_iter: int = 200, tol: float = 1e-6) -> StochasticDist:
    """Pure NumPy/SciPy 1D Gaussian Mixture EM fitter with AIC and KS goodness-of-fit."""
    x = np.asarray(data, dtype=float)
    n = len(x)
    qs = np.linspace(1 / (k + 1), k / (k + 1), k)
    mus = np.quantile(x, qs)
    sigmas = np.full(k, max(np.std(x) / k, 1e-3))
    weights = np.full(k, 1.0 / k)

    prev_ll = -np.inf
    for _ in range(max_iter):
        pdfs = np.column_stack([
            weights[j] * stats.norm.pdf(x, loc=mus[j], scale=max(sigmas[j], 1e-6))
            for j in range(k)
        ])
        denom = np.maximum(pdfs.sum(axis=1, keepdims=True), 1e-300)
        resp = pdfs / denom
        ll = float(np.sum(np.log(denom)))
        nk = resp.sum(axis=0)
        weights = np.maximum(nk / n, 1e-6)
        weights /= weights.sum()
        mus = (resp.T @ x) / np.maximum(nk, 1e-9)
        sigmas = np.sqrt(np.maximum(
            np.array([np.sum(resp[:, j] * (x - mus[j]) ** 2) / max(nk[j], 1e-9) for j in range(k)]),
            1e-6,
        ))
        if abs(ll - prev_ll) < tol:
            break
        prev_ll = ll

    order = np.argsort(mus)
    params = []
    for j in order:
        params.extend([round(float(weights[j]), 6), round(float(mus[j]), 6), round(float(sigmas[j]), 6)])
    dist = StochasticDist("GMM", tuple(params))
    ks_stat, ks_p = stats.kstest(x, dist.cdf)
    dist.fit_meta = {
        "loglik": prev_ll,
        "aic": 2 * (3 * k - 1) - 2 * prev_ll,
        "ks_stat": float(ks_stat),
        "ks_p": float(ks_p),
    }
    return dist


def bayes_update(prior: StochasticDist, stat1: float, stat2: float) -> StochasticDist:
    """Closed-form conjugate Bayesian updates (Beta-Binomial and Gamma-Poisson)."""
    match prior.kind.strip().lower():
        case "beta":
            a0, b0 = prior.params
            return StochasticDist("Beta", (a0 + stat1, b0 + (stat2 - stat1)))
        case "gamma" | "gam":
            a0, l0 = prior.params
            return StochasticDist("Gam", (a0 + stat1, l0 + stat2))
        case _:
            raise ValueError(f"No conjugate update configured for prior '{prior.kind}'.")


@dataclass
class ModifierStep:
    kind: str  # "fill_missing" | "clip_outliers" | "log" | "zscore"
    enabled: bool = True
    params: dict = field(default_factory=dict)


@dataclass
class ColumnModifierStack:
    col_letter: str
    steps: list[ModifierStep] = field(default_factory=list)

    def apply(self, raw_values: list[float | None]) -> list[float | None]:
        arr = np.array([np.nan if v is None else float(v) for v in raw_values], dtype=float)
        for step in self.steps:
            if not step.enabled:
                continue
            match step.kind:
                case "fill_missing":
                    valid = arr[~np.isnan(arr)]
                    if len(valid):
                        strat = step.params.get("strategy", "mean")
                        fill = float(np.median(valid) if strat == "median" else np.mean(valid))
                        arr = np.where(np.isnan(arr), fill, arr)
                case "clip_outliers":
                    k = float(step.params.get("iqr_mult", 1.5))
                    valid = arr[~np.isnan(arr)]
                    if len(valid) >= 4:
                        q1, q3 = np.percentile(valid, [25, 75])
                        iqr = q3 - q1
                        arr = np.clip(arr, q1 - k * iqr, q3 + k * iqr)
                case "log":
                    arr = np.where(arr > 0, np.log(arr), np.nan)
                case "zscore":
                    valid = arr[~np.isnan(arr)]
                    if len(valid) >= 2 and np.std(valid) > 0:
                        arr = (arr - np.mean(valid)) / np.std(valid)
        return [None if np.isnan(x) else float(x) for x in arr]


# ── 4. SheetGraph: Correlated Stochastic DAG Engine ──────────────────────────

class SheetGraph:
    def __init__(self, base_seed: int = 2026):
        self.cells: dict[str, CellNode] = {}
        self.evaluator = ExpressionEvaluator()
        self.base_seed = base_seed

    def get_or_create(self, address: str) -> CellNode:
        addr = address.strip().upper()
        if addr not in self.cells:
            self.cells[addr] = CellNode(address=addr)
        return self.cells[addr]

    def _cell_seed(self, addr: str) -> int:
        return int(
            hashlib.blake2b(f"{self.base_seed}:{addr}".encode(), digest_size=4).hexdigest(),
            16,
        )

    def _parse_formula_into_node(self, node: CellNode, formula_body: str) -> set[str]:
        """Unified parser hook: handles [], {}, ranges A1:A50, and E1 collision safety."""
        rewritten, range_map = encode_ranges_for_sympy(formula_body)
        parsed = self.evaluator.parse_symbolic(rewritten, evaluate=True, mode="sheet")
        node.expr = parsed
        node.range_map = range_map

        new_up: set[str] = set()
        for addrs in range_map.values():
            for a in addrs:
                new_up.add(a)
                self.get_or_create(a)
        for sym in parsed.free_symbols:
            sn = str(sym).upper()
            if _CELL_ADDR_PATTERN.match(sn):
                new_up.add(sn)
                self.get_or_create(sn)
        return new_up

    def set_cell(self, address: str, raw_input: str):
        addr = address.strip().upper()
        node = self.get_or_create(addr)
        node.raw_input = raw_input.strip()
        node.error = None
        node.range_map = {}

        new_upstream: set[str] = set()
        text = node.raw_input

        try:
            match text:
                case "":
                    node.expr = None

                case s if _DIST_PATTERN.match(s):
                    m = _DIST_PATTERN.match(s)
                    kind, args_str = m.group(1), m.group(2)
                    params = tuple(
                        float(self.evaluator.parse_symbolic(a, mode="calc").evalf())
                        for a in args_str.split(",")
                        if a.strip()
                    )
                    node.expr = StochasticDist(kind, params, seed=self._cell_seed(addr))

                case s if s.startswith("="):
                    new_upstream = self._parse_formula_into_node(node, s[1:])

                case s:
                    try:
                        node.expr = sp.Rational(s)
                    except Exception:
                        node.expr = s

        except Exception as exc:
            node.error = str(exc)
            node.expr = None

        # O(1) set-difference edge rewiring
        for old_p in node.upstream - new_upstream:
            self.cells[old_p].downstream.discard(addr)
        for new_p in new_upstream - node.upstream:
            self.cells[new_p].downstream.add(addr)

        node.upstream = new_upstream
        self._propagate_downstream(addr)

    def _propagate_downstream(self, start_addr: str):
        affected: set[str] = set()
        visit_queue = deque([start_addr])
        while visit_queue:
            curr = visit_queue.popleft()
            for child in self.cells[curr].downstream:
                if child not in affected:
                    affected.add(child)
                    visit_queue.append(child)

        # Include start_addr in all_nodes so cycles (K1 <-> L1) are flagged immediately
        all_nodes = affected | {start_addr}
        in_degree = {
            addr: len(self.cells[addr].upstream & all_nodes)
            for addr in all_nodes
        }
        ready = deque([addr for addr, deg in in_degree.items() if deg == 0])
        evaluated = 0

        while ready:
            curr_addr = ready.popleft()
            self._evaluate_single_node(self.cells[curr_addr])
            evaluated += 1
            for child_addr in self.cells[curr_addr].downstream:
                if child_addr in in_degree:
                    in_degree[child_addr] -= 1
                    if in_degree[child_addr] == 0:
                        ready.append(child_addr)

        if evaluated < len(all_nodes):
            for addr, deg in in_degree.items():
                if deg > 0:
                    self.cells[addr].error = "Circular Reference"
                    self.cells[addr].cached_value = None

    def _resolve_sheet_operator(self, node: CellNode, f: sp.Expr):
        """Dispatches range & stochastic functions (CDF, SF, TVAR, STOPLOSS, FITGMM, BAYESUPDATE, SUM/AVG)."""
        op = getattr(f.func, "__name__", "").upper()
        args = f.args

        def _range_nums(tok_sym) -> np.ndarray:
            addrs = node.range_map.get(str(tok_sym), [])
            vals = []
            for a in addrs:
                cv = self.cells[a].cached_value
                if isinstance(cv, StochasticDist):
                    vals.append(cv.mean)
                elif isinstance(cv, sp.Expr) and cv.is_number:
                    vals.append(float(cv.evalf()))
            return np.asarray(vals, dtype=float)

        def _scalar(arg) -> float:
            sn = str(arg).upper()
            if sn in self.cells and isinstance(self.cells[sn].cached_value, sp.Expr):
                return float(self.cells[sn].cached_value.evalf())
            return float(arg.evalf())

        def _dist(arg) -> StochasticDist:
            sn = str(arg).upper()
            cv = self.cells[sn].cached_value if sn in self.cells else None
            if not isinstance(cv, StochasticDist):
                raise ValueError(f"{op} expects a StochasticDist cell; got {sn}")
            return cv

        match op:
            case "CDF":
                return sp.Float(_dist(args[0]).cdf(_scalar(args[1])))
            case "SF":
                return sp.Float(_dist(args[0]).sf(_scalar(args[1])))
            case "QUANTILE" | "INVCDF" | "VAR":
                return sp.Float(_dist(args[0]).quantile(_scalar(args[1])))
            case "TVAR":
                return sp.Float(_dist(args[0]).tvar(_scalar(args[1])))
            case "STOPLOSS":
                lim = _scalar(args[2]) if len(args) > 2 else np.inf
                return sp.Float(_dist(args[0]).stop_loss(_scalar(args[1]), lim))
            case "FITGMM":
                k = int(_scalar(args[1])) if len(args) > 1 else 2
                dist = fit_gmm_1d(_range_nums(args[0]), k=k)
                dist.seed = self._cell_seed(node.address)
                return dist
            case "BAYESUPDATE":
                dist = bayes_update(_dist(args[0]), _scalar(args[1]), _scalar(args[2]))
                dist.seed = self._cell_seed(node.address)
                return dist
            case "SUM":
                return sp.Float(float(np.sum(_range_nums(args[0]))))
            case "AVG" | "AVERAGE":
                return sp.Float(float(np.mean(_range_nums(args[0]))))
            case "MIN":
                return sp.Float(float(np.min(_range_nums(args[0]))))
            case "MAX":
                return sp.Float(float(np.max(_range_nums(args[0]))))
            case "COUNT":
                return sp.Integer(int(len(_range_nums(args[0]))))
            case _:
                return None

    def _evaluate_single_node(self, node: CellNode):
        if node.error is not None and node.error != "Circular Reference":
            node.cached_value = None
            return
        node.error = None

        try:
            match node.expr:
                case None | str():
                    node.root_expr = None
                    node.apply_core_rounding(node.expr)
                case StochasticDist():
                    node.root_expr = sp.Symbol(node.address)
                    node.cached_value = node.expr
                case sp.Expr() as f:
                    if not node.upstream:
                        node.root_expr = sp.Symbol(node.address)
                        node.apply_core_rounding(f)
                        return

                    # 1. Direct sheet-level operator dispatch (CDF, TVAR, FITGMM, BAYESUPDATE, SUM...)
                    op_res = self._resolve_sheet_operator(node, f)
                    if op_res is not None:
                        node.root_expr = sp.Symbol(node.address)
                        node.apply_core_rounding(op_res)
                        return

                    # 2. Expand upstream formulas back to root cells (stopping at core_dp boundaries)
                    root_subs = {}
                    for p_addr in node.upstream:
                        p = self.cells[p_addr]
                        if p.error:
                            node.error = f"Ref {p_addr}"
                            node.cached_value = None
                            return
                        p_sym = sp.Symbol(p_addr)
                        if p.upstream and p.core_dp is None and p.root_expr is not None:
                            root_subs[p_sym] = p.root_expr
                        else:
                            root_subs[p_sym] = p_sym

                    expanded = sp.simplify(f.subs(root_subs))
                    node.root_expr = expanded

                    det_subs, root_stoch = {}, {}
                    for sym in expanded.free_symbols:
                        sn = str(sym).upper()
                        if sn in self.cells:
                            cv = self.cells[sn].cached_value
                            match cv:
                                case StochasticDist() as d:
                                    root_stoch[sym] = d
                                case sp.Expr() as v:
                                    det_subs[sym] = v
                                case None:
                                    det_subs[sym] = sp.Integer(0)

                    expr_det = expanded.subs(det_subs)
                    active_stoch = {
                        s: d for s, d in root_stoch.items() if s in expr_det.free_symbols
                    }

                    if not active_stoch:
                        node.apply_core_rounding(expr_det)
                        return

                    syms = tuple(active_stoch.keys())
                    arrays = [active_stoch[s].sample() for s in syms]
                    fn = sp.lambdify(syms, expr_det, "numpy")
                    out_samples = np.asarray(fn(*arrays), dtype=float)
                    if out_samples.ndim == 0:
                        out_samples = np.full(len(arrays[0]), float(out_samples))

                    # Exact analytical moments when linear in independent root stochastic cells
                    grads = [sp.diff(expr_det, s) for s in syms]
                    exact_mean = exact_var = None
                    if all(not (g.free_symbols & set(syms)) for g in grads):
                        exact_mean = expr_det.subs(
                            {s: active_stoch[s].exact_mean for s in syms}
                        )
                        exact_var = sum(
                            (g ** 2) * active_stoch[s].exact_var
                            for g, s in zip(grads, syms)
                        )

                    node.cached_value = StochasticDist(
                        "empirical",
                        _samples=out_samples,
                        exact_mean=exact_mean,
                        exact_var=exact_var,
                    )
        except Exception as exc:
            node.error = str(exc)
            node.cached_value = None

    def compute_sensitivities(self, target_addr: str) -> dict[str, dict]:
        """Symbolic partial derivatives dY/dX_i and elasticities for Sensitivity Heatmap."""
        t_node = self.cells[target_addr.upper()]
        if t_node.root_expr is None:
            return {}
        base_env = {}
        for sym in t_node.root_expr.free_symbols:
            sn = str(sym).upper()
            if sn in self.cells:
                cv = self.cells[sn].cached_value
                base_env[sym] = (
                    cv.exact_mean
                    if isinstance(cv, StochasticDist)
                    else (cv if isinstance(cv, sp.Expr) else sp.Integer(0))
                )
        y0 = float(t_node.root_expr.subs(base_env).evalf())
        out = {}
        for sym, x0_expr in base_env.items():
            dY_dX = float(sp.diff(t_node.root_expr, sym).subs(base_env).evalf())
            x0 = float(x0_expr.evalf())
            out[str(sym)] = {
                "partial": dY_dX,
                "elasticity": (x0 / y0) * dY_dX if y0 != 0 else 0.0,
            }
        return out

    def evaluate_shock_delta(self, target_addr: str, shock_map: dict[str, float]) -> dict:
        """Phantom Branch overlay: evaluates shocked root inputs without mutating base state."""
        t_node = self.cells[target_addr.upper()]
        if t_node.root_expr is None:
            return {"base": 0.0, "shock": 0.0, "delta": 0.0, "pct": 0.0}
        base_env = {
            sym: (
                self.cells[str(sym).upper()].cached_value.exact_mean
                if isinstance(self.cells[str(sym).upper()].cached_value, StochasticDist)
                else self.cells[str(sym).upper()].cached_value
            )
            for sym in t_node.root_expr.free_symbols
            if str(sym).upper() in self.cells
        }
        shock_env = {
            **base_env,
            **{
                sp.Symbol(k.upper()): sp.Rational(str(v))
                for k, v in shock_map.items()
                if sp.Symbol(k.upper()) in base_env
            },
        }
        y_base = float(t_node.root_expr.subs(base_env).evalf())
        y_shock = float(t_node.root_expr.subs(shock_env).evalf())
        return {
            "base": y_base,
            "shock": y_shock,
            "delta": y_shock - y_base,
            "pct": ((y_shock - y_base) / y_base * 100.0) if y_base else 0.0,
        }

    def find_dead_wood(self) -> list[str]:
        return sorted(
            a for a, n in self.cells.items()
            if n.raw_input and not n.downstream and not n.pinned_hud
        )