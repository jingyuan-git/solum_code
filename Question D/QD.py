import sys


def solve_case(n, k, edges):
    t = n - k

    g = [[] for _ in range(n + 1)]
    for u, v in edges:
        g[u].append(v)
        g[v].append(u)

    # Iterative DFS rooted at 1 to get parent and subtree sizes.
    parent = [0] * (n + 1)
    order = [1]
    parent[1] = -1

    for u in order:
        for v in g[u]:
            if v == parent[u]:
                continue
            parent[v] = u
            order.append(v)

    sub = [1] * (n + 1)
    for u in reversed(order):
        p = parent[u]
        if p > 0:
            sub[p] += sub[u]

    # For each node x, consider components created by removing x.
    # If root r is in a component of size c, subtree_r(x) = n - c.
    # x can be LCA of some k-set iff subtree_r(x) >= k  <=>  c <= n-k.
    ans = 0
    for x in range(1, n + 1):
        cnt = 1  # root r = x always works (subtree size = n)
        for y in g[x]:
            if parent[y] == x:
                comp = sub[y]
            else:
                comp = n - sub[x]
            if comp <= t:
                cnt += comp
        ans += cnt

    return ans


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    it = iter(data)
    tc = next(it)
    out = []

    for _ in range(tc):
        n = next(it)
        k = next(it)
        edges = [(next(it), next(it)) for _ in range(n - 1)]
        out.append(str(solve_case(n, k, edges)))

    sys.stdout.write("\n".join(out))


if __name__ == "__main__":
    main()
