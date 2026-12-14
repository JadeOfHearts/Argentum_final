from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
import re
import sympy as sp
import numpy as np
from scipy import stats

from Main_files.utilities.utils import ExpressionEvaluator


# ── 1. Exact Actuarial & Quantitative Distribution Object ────────────────────

@dataclass
class StochasticDist:
    """
    A live probability distribution inside a cell.
    • Exact analytical moments (E[X], Var(X)) via SymPy Rationals.
    • Supports parametric distributions, Gaussian Mixture Models (GMM),
      and derived/empirical distributions created by formulas!
    """
    kind: str
    params: tuple[float, ...] = ()
    _samples: np.ndarray | None = field(default=None, repr=False)
    exact_mean: sp.Expr | None = field(default=None)
    exact_var: sp.Expr | None = field(default=None)

    def __post_init__(self):
        kind_clean = self.kind.strip().lower()

        # If this is a derived/empirical distribution created by a formula,
        # exact_mean and exact_var may already be provided; if not, compute from _samples.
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
                self.exact_var  = p * (1 - p)

            case ("binomial" | "bi", (n, p)):
                self.exact_mean = n * p
                self.exact_var  = n * p * (1 - p)

            case ("geometric" | "geo", (p,)):
                self.exact_mean = 1 / p
                self.exact_var  = (1 - p) / (p ** 2)

            case ("negbinomial" | "negative_binomial" | "nb", (r, p)):
                self.exact_mean = r / p
                self.exact_var  = r * (1 - p) / (p ** 2)

            case ("poisson" | "poi", (lam,)):
                self.exact_mean = lam
                self.exact_var  = lam

            # ── Continuous Distributions ──
            case ("uniform" | "u", (a, b)):
                self.exact_mean = (a + b) / 2
                self.exact_var  = ((b - a) ** 2) / 12

            case ("normal" | "n", (mu, sigma)):
                self.exact_mean = mu
                self.exact_var  = sigma ** 2

            case ("lognormal" | "ln", (mu, sigma)):
                self.exact_mean = sp.exp(mu + (sigma ** 2) / 2)
                self.exact_var  = (sp.exp(sigma ** 2) - 1) * sp.exp(2 * mu + sigma ** 2)

            case ("exponential" | "exp", (lam,)):
                self.exact_mean = 1 / lam
                self.exact_var  = 1 / (lam ** 2)

            case ("gamma" | "gam", (alpha, lam)):
                self.exact_mean = alpha / lam
                self.exact_var  = alpha / (lam ** 2)

            case ("weibull" | "wei", (k, lam)):
                self.exact_mean = lam * sp.gamma(1 + 1 / k)
                self.exact_var  = (lam ** 2) * (sp.gamma(1 + 2 / k) - (sp.gamma(1 + 1 / k)) ** 2)

            case ("beta", (alpha, beta)):
                self.exact_mean = alpha / (alpha + beta)
                self.exact_var  = (alpha * beta) / (((alpha + beta) ** 2) * (alpha + beta + 1))

            case ("pareto" | "par", (alpha, xm)):
                self.exact_mean = (alpha * xm) / (alpha - 1) if alpha > 1 else sp.oo
                self.exact_var  = ((xm ** 2) * alpha) / (((alpha - 1) ** 2) * (alpha - 2)) if alpha > 2 else sp.oo

            # ── Gaussian Mixture Model: ~GMM(w1, mu1, sig1, w2, mu2, sig2, ...) ──
            case ("gmm", triplets) if len(triplets) >= 3 and len(triplets) % 3 == 0:
                K = len(triplets) // 3
                weights = [triplets[3 * k]     for k in range(K)]
                mus     = [triplets[3 * k + 1] for k in range(K)]
                sigmas  = [triplets[3 * k + 2] for k in range(K)]
                w_sum   = sum(weights)
                # Normalize weights so they always sum to 1
                norm_w  = [w / w_sum for w in weights]

                self.exact_mean = sum(w * m for w, m in zip(norm_w, mus))
                second_moment   = sum(w * (s ** 2 + m ** 2) for w, m, s in zip(norm_w, mus, sigmas))
                self.exact_var  = second_moment - (self.exact_mean ** 2)

            case _:
                raise ValueError(f"Unsupported distribution or parameter count: {self.kind}{self.params}")

    @property
    def mean(self) -> float:
        return float(self.exact_mean.evalf())

    @property
    def var(self) -> float:
        return float(self.exact_var.evalf())

    @property
    def std(self) -> float:
        return float(sp.sqrt(self.exact_var).evalf())

    def _scipy_dist(self):
        p = [float(x) for x in self.params]
        match self.kind.strip().lower():
            case "bernoulli" | "bern":                  return stats.bernoulli(p[0])
            case "binomial" | "bi":                     return stats.binom(int(p[0]), p[1])
            case "geometric" | "geo":                   return stats.geom(p[0])
            case "negbinomial" | "negative_binomial" | "nb":
                return stats.nbinom(p[0], p[1], loc=p[0])
            case "poisson" | "poi":                     return stats.poisson(p[0])
            case "uniform" | "u":                       return stats.uniform(loc=p[0], scale=p[1] - p[0])
            case "normal" | "n":                        return stats.norm(loc=p[0], scale=p[1])
            case "lognormal" | "ln":                    return stats.lognorm(s=p[1], scale=np.exp(p[0]))
            case "exponential" | "exp":                 return stats.expon(scale=1.0 / p[0])
            case "gamma" | "gam":                       return stats.gamma(a=p[0], scale=1.0 / p[1])
            case "weibull" | "wei":                     return stats.weibull_min(c=p[0], scale=p[1])
            case "beta":                                return stats.beta(a=p[0], b=p[1])
            case "pareto" | "par":                      return stats.pareto(b=p[0], scale=p[1])
            case _:                                     return None

    def sample(self, n_sims: int = 10_000) -> np.ndarray:
        """Returns cached Monte Carlo draws so the variable is consistent across the sheet."""
        if self._samples is not None and len(self._samples) == n_sims:
            return self._samples

        kind_clean = self.kind.strip().lower()
        if kind_clean == "gmm":
            rng = np.random.default_rng(42)
            p = [float(x) for x in self.params]
            K = len(p) // 3
            weights = np.array([p[3 * k] for k in range(K)], dtype=float)
            weights /= weights.sum()
            mus    = [p[3 * k + 1] for k in range(K)]
            sigmas = [p[3 * k + 2] for k in range(K)]
            # Flip the K-sided coin for each simulation draw
            regimes = rng.choice(K, size=n_sims, p=weights)
            draws = np.empty(n_sims, dtype=float)
            for k in range(K):
                mask = (regimes == k)
                draws[mask] = rng.normal(mus[k], sigmas[k], size=mask.sum())
            self._samples = draws
            return self._samples

        dist = self._scipy_dist()
        if dist is not None:
            self._samples = np.asarray(dist.rvs(size=n_sims, random_state=42), dtype=float)
            return self._samples

        raise ValueError(f"Cannot sample distribution kind: {self.kind}")

    def cdf(self, x: float) -> float:
        """F(x) = P(X <= x)."""
        kind_clean = self.kind.strip().lower()
        match kind_clean:
            case "empirical":
                return float(np.mean(self._samples <= float(x)))
            case "gmm":
                p = [float(v) for v in self.params]
                K = len(p) // 3
                w_sum = sum(p[3 * k] for k in range(K))
                return float(sum(
                    (p[3 * k] / w_sum) * stats.norm.cdf(float(x), loc=p[3 * k + 1], scale=p[3 * k + 2])
                    for k in range(K)
                ))
            case _:
                return float(self._scipy_dist().cdf(float(x)))

    def sf(self, x: float) -> float:
        """Survival Function S(x) = P(X > x) = 1 - F(x)."""
        kind_clean = self.kind.strip().lower()
        match kind_clean:
            case "empirical":
                return float(np.mean(self._samples > float(x)))
            case "gmm":
                p = [float(v) for v in self.params]
                K = len(p) // 3
                w_sum = sum(p[3 * k] for k in range(K))
                return float(sum(
                    (p[3 * k] / w_sum) * stats.norm.sf(float(x), loc=p[3 * k + 1], scale=p[3 * k + 2])
                    for k in range(K)
                ))
            case _:
                return float(self._scipy_dist().sf(float(x)))

    def quantile(self, q: float) -> float:
        """Inverse CDF (Value-at-Risk at confidence level q)."""
        kind_clean = self.kind.strip().lower()
        match kind_clean:
            case "empirical" | "gmm":
                return float(np.quantile(self.sample(), float(q)))
            case _:
                return float(self._scipy_dist().ppf(float(q)))

    def tvar(self, q: float) -> float:
        """Tail Value-at-Risk (Expected Shortfall): E[X | X > VaR(q)]."""
        samples = self.sample()
        var_q = np.quantile(samples, float(q))
        tail = samples[samples >= var_q]
        return float(np.mean(tail)) if len(tail) > 0 else float(var_q)


# ── 2. CellNode (With Visual vs. Core Rounding) ──────────────────────────────

@dataclass
class CellNode:
    address: str
    raw_input: str = ""
    visual_dp: int | None = 4
    core_dp: int | None = None

    symbol: sp.Symbol = field(init=False)
    expr: sp.Expr | StochasticDist | str | None = None
    cached_value: sp.Expr | StochasticDist | str | None = None
    error: str | None = None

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
                exact_dec = Decimal(str(sym_val.evalf(30))).quantize(quantizer, rounding=ROUND_HALF_UP)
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


# ── 3. SheetGraph: Instant Rewiring & Full Stochastic Propagation ────────────

_DIST_PATTERN = re.compile(r"^~\s*([a-zA-Z_]+)\((.*)\)$")
_CELL_ADDR_PATTERN = re.compile(r"^[A-Z]+[1-9][0-9]*$")


class SheetGraph:
    def __init__(self):
        self.cells: dict[str, CellNode] = {}
        self.evaluator = ExpressionEvaluator()

    def get_or_create(self, address: str) -> CellNode:
        addr = address.strip().upper()
        if addr not in self.cells:
            self.cells[addr] = CellNode(address=addr)
        return self.cells[addr]

    def set_cell(self, address: str, raw_input: str):
        addr = address.strip().upper()
        node = self.get_or_create(addr)
        node.raw_input = raw_input.strip()
        node.error = None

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
                        float(self.evaluator.parse_symbolic(a).evalf())
                        for a in args_str.split(",") if a.strip()
                    )
                    node.expr = StochasticDist(kind, params)

                case s if s.startswith("="):
                    # Delegate bracket & symbol conversion to utils.ExpressionEvaluator!
                    parsed_expr = self.evaluator.parse_symbolic(s[1:])
                    node.expr = parsed_expr
                    for sym in parsed_expr.free_symbols:
                        sym_name = str(sym).upper()
                        if _CELL_ADDR_PATTERN.match(sym_name):
                            new_upstream.add(sym_name)
                            self.get_or_create(sym_name)

                case s:
                    try:
                        node.expr = sp.Rational(s)
                    except Exception:
                        node.expr = s

        except Exception as exc:
            node.error = str(exc)
            node.expr = None

        # O(1) Set-Difference Rewiring
        severed_parents = node.upstream - new_upstream
        added_parents   = new_upstream - node.upstream

        for old_p in severed_parents:
            self.cells[old_p].downstream.discard(addr)
        for new_p in added_parents:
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

        all_nodes = affected | {start_addr}
        in_degree: dict[str, int] = {
            cell_addr: len(self.cells[cell_addr].upstream & all_nodes)
            for cell_addr in all_nodes
        }

        # Only start with nodes whose in-degree within the affected subgraph is 0
        ready = deque([a for a, deg in in_degree.items() if deg == 0])
        evaluated_count = 0

        while ready:
            curr_addr = ready.popleft()
            self._evaluate_single_node(self.cells[curr_addr])
            evaluated_count += 1

            for child_addr in self.cells[curr_addr].downstream:
                if child_addr in in_degree:
                    in_degree[child_addr] -= 1
                    if in_degree[child_addr] == 0:
                        ready.append(child_addr)

        # Circular Reference Guard: any node still left with in_degree > 0 is in a cycle!
        if evaluated_count < len(all_nodes):
            for cell_addr, deg in in_degree.items():
                if deg > 0:
                    c_node = self.cells[cell_addr]
                    c_node.error = "Circular Reference"
                    c_node.cached_value = None

    def _evaluate_single_node(self, node: CellNode):
        """Evaluates a single cell node, supporting Full Stochastic Propagation."""
        if node.error is not None and node.error != "Circular Reference":
            node.cached_value = None
            return
        node.error = None

        match node.expr:
            case None | str() | StochasticDist():
                node.apply_core_rounding(node.expr)
                return

            case sp.Expr() as formula:
                # 1. Check upstream parents and separate deterministic vs. stochastic parents
                det_subs: dict[sp.Symbol, sp.Expr] = {}
                stoch_parents: dict[sp.Symbol, StochasticDist] = {}

                for parent_addr in node.upstream:
                    parent = self.cells[parent_addr]
                    if parent.error is not None:
                        node.error = f"Ref {parent_addr}"
                        node.cached_value = None
                        return

                    # Match the case-sensitive symbol used in the formula
                    sym = sp.Symbol(parent_addr)
                    match parent.cached_value:
                        case None:
                            det_subs[sym] = sp.Integer(0)
                        case StochasticDist() as dist:
                            stoch_parents[sym] = dist
                        case sp.Expr() as val:
                            det_subs[sym] = val
                        case other:
                            node.error = f"Type {parent_addr}"
                            node.cached_value = None
                            return

                # Normalize any lowercase cell symbols (e.g., a1 -> A1) inside the formula
                sym_map = {s: sp.Symbol(str(s).upper()) for s in formula.free_symbols if _CELL_ADDR_PATTERN.match(str(s).upper())}
                expr_clean = formula.xreplace(sym_map)

                # 2. Handle special distribution query functions: CDF(A1, x), SF(A1, x), QUANTILE(A1, q), TVAR(A1, q), MEAN(A1), STD(A1)
                expr_clean = self._resolve_dist_functions(expr_clean, det_subs, stoch_parents)

                # Substitute all known deterministic numbers first
                expr_subbed = expr_clean.subs(det_subs)

                # Re-check which stochastic symbols still remain in the expression
                active_stoch = {s: d for s, d in stoch_parents.items() if s in expr_subbed.free_symbols}

                match len(active_stoch):
                    case 0:
                        # Purely deterministic result!
                        node.apply_core_rounding(expr_subbed)

                    case _:
                        # ── FULL STOCHASTIC PROPAGATION ──
                        try:
                            # Propagate 10,000 Monte Carlo samples via vectorized sp.lambdify
                            syms_tuple = tuple(active_stoch.keys())
                            sample_arrays = [active_stoch[s].sample() for s in syms_tuple]
                            fast_fn = sp.lambdify(syms_tuple, expr_subbed, modules="numpy")
                            out_samples = np.asarray(fast_fn(*sample_arrays), dtype=float)

                            # Check if expr_subbed is linear in all stochastic variables for EXACT SymPy moments
                            exact_mean = None
                            exact_var  = None
                            grads = [sp.diff(expr_subbed, s) for s in syms_tuple]
                            if all(not (g.free_symbols & set(syms_tuple)) for g in grads):
                                # Linear combination! E[Y] and Var(Y) are 100% exact in SymPy:
                                exact_mean = expr_subbed.subs({s: active_stoch[s].exact_mean for s in syms_tuple})
                                exact_var  = sum((g ** 2) * active_stoch[s].exact_var for g, s in zip(grads, syms_tuple))

                            node.cached_value = StochasticDist(
                                kind="empirical",
                                _samples=out_samples,
                                exact_mean=exact_mean,
                                exact_var=exact_var,
                            )
                        except Exception as exc:
                            node.error = str(exc)
                            node.cached_value = None

    def _resolve_dist_functions(
        self,
        expr: sp.Expr,
        det_subs: dict[sp.Symbol, sp.Expr],
        stoch_parents: dict[sp.Symbol, StochasticDist],
    ) -> sp.Expr:
        """Evaluates inline spreadsheet functions like CDF(A1, 110), SF(A1, 110), QUANTILE(A1, 0.95), TVAR(A1, 0.99)."""
        replacements = {}
        for func_call in expr.atoms(sp.Function):
            fname = func_call.func.__name__.upper()
            args  = func_call.args
            if not args:
                continue
            first_arg = args[0]
            if first_arg in stoch_parents:
                dist = stoch_parents[first_arg]
                match (fname, len(args)):
                    case ("MEAN", 1):
                        replacements[func_call] = dist.exact_mean
                    case ("VAR", 1):
                        replacements[func_call] = dist.exact_var
                    case ("STD", 1):
                        replacements[func_call] = sp.sqrt(dist.exact_var)
                    case ("CDF", 2):
                        x_val = float(args[1].subs(det_subs).evalf())
                        replacements[func_call] = sp.Rational(str(dist.cdf(x_val)))
                    case ("SF", 2):
                        x_val = float(args[1].subs(det_subs).evalf())
                        replacements[func_call] = sp.Rational(str(dist.sf(x_val)))
                    case ("QUANTILE" | "INVCDF", 2):
                        q_val = float(args[1].subs(det_subs).evalf())
                        replacements[func_call] = sp.Rational(str(dist.quantile(q_val)))
                    case ("TVAR", 2):
                        q_val = float(args[1].subs(det_subs).evalf())
                        replacements[func_call] = sp.Rational(str(dist.tvar(q_val)))

        return expr.xreplace(replacements) if replacements else expr