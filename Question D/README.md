# Question D (Section B)

## Problem Restatement
For each root `r`, define `f(r)` as the number of distinct nodes that can appear as the LCA of some set of `k` distinct nodes.
We need:

\[
\sum_{r=1}^{n} f(r)
\]

with constraints up to `2e5` nodes total.

## Key Observation
For a fixed root `r`, a node `x` can be LCA of some `k`-node set **iff** rooted subtree size of `x` is at least `k`.

Reason:
- If `subtree_r(x) >= k`, choose `x` itself plus any `k-1` nodes in its subtree; LCA is `x`.
- If `subtree_r(x) < k`, impossible because all nodes whose LCA can be `x` must lie in `x`'s subtree.

So:
- `f(r) = count of nodes x with subtree_r(x) >= k`.

## Re-root Counting Trick
Fix a node `x` and count how many roots `r` make `subtree_r(x) >= k`.

If we remove `x`, tree splits into components with sizes `c1, c2, ..., cd`.
For any root `r` inside component `ci`:
- `subtree_r(x) = n - ci`.

Condition `subtree_r(x) >= k` becomes:
- `n - ci >= k`  <=>  `ci <= n-k`.

Also for `r = x`, subtree size is `n`, always valid.

Therefore:
\[
count_x = 1 + \sum_{i: c_i \le n-k} c_i
\]

Final answer:
\[
\sum_x count_x
\]

## Implementation Details
1. Root tree once at node `1`.
2. Compute `parent[]` and `sub[]` (subtree sizes) in `O(n)` via iterative DFS.
3. For each node `x`, each neighbor `y` defines one component size after removing `x`:
- If `y` is child of `x`: `comp = sub[y]`
- Else (`y` is parent side): `comp = n - sub[x]`
4. Add `comp` if `comp <= n-k`.

Total complexity per test case:
- `O(n)` time
- `O(n)` memory

## Input File
Put your test input in this file:

- [input.txt](/media/psf/Codes/solum/Question D/input.txt)

Format:
- First line: `t` (number of test cases)
- For each test case:
- One line: `n k`
- Next `n-1` lines: `u v`

Example:
```text
4
2 2
1 2
5 3
1 2
1 3
1 4
1 5
6 3
1 2
1 3
2 4
2 5
3 6
10 5
1 2
2 3
3 4
1 5
4 6
6 7
6 8
6 9
7 10
```

Expected output:
```text
2
9
17
35
```

## Run
```bash
python3 "Question D/QD.py" < "Question D/input.txt"
```

## Correctness Status
The formula was validated by brute force on many random small trees (all matched).
