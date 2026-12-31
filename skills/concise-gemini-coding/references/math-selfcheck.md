# Independent Numerical & Dimensional Self-Check Protocol

Before declaring any modeling or optimization task complete, run a short independent verification script from the raw problem input:

1. **Normalize every unit explicitly**: convert tons→kg (`*1000`), hours→minutes (`*60`), wan-CNY→CNY (`*10000`), percent→ratio (`/100`) at ingestion; never mix raw numbers in equations.
2. **Verify integrality and bounds**: assert every integer decision variable has `type(x) is int`, `x >= 0`, and satisfies per-zone and fleet-wide caps.
3. **Recompute every constraint independently**: re-evaluate payload requirements (including reserve margins), labor/time budgets, and conservation equations directly from raw inputs without calling solver helper functions; assert zero violations (`slack >= -1e-6`).
4. **Recompute objective from scratch**: sum fixed costs, step/activation fees, and progressive tiered tariffs independently; assert `|reported_total - recomputed_total| < 1e-6`.
5. **Check non-convex / discrete optimality**: do not rely on rounded continuous relaxations or single-pass greedy heuristics; verify no neighboring or zero-activation integer point yields a strictly lower feasible cost.
6. **Test at least one perturbed input**: verify the solver works on a modified scenario with no hardcoded constants.
