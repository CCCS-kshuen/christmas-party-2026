#!/usr/bin/env python3
"""Reference solver. Usage: solve.py <input.txt>  -> prints part 1 and part 2 answers."""
import re
import sys
from collections import defaultdict, deque

SRC, DST = "krampus-laptop", "sleigh-ctl"


def parse(text: str) -> dict[tuple[str, str], int]:
    rules = {}
    for s, d, c in re.findall(r"^(\S+) -> (\S+) cost=(\d+)$", text, re.M):
        rules[(s, d)] = int(c)
    return rules


def reachable(rules) -> set[str]:
    adj = defaultdict(list)
    for s, d in rules:
        adj[s].append(d)
    seen, todo = {SRC}, [SRC]
    while todo:
        for nxt in adj[todo.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def part1(rules) -> int:
    seen = reachable(rules)
    return sum(c for (s, _), c in rules.items() if s in seen)


def part2(rules) -> int:
    # Max flow (Edmonds-Karp) == min total cost of rules to cut.
    cap = defaultdict(int)
    adj = defaultdict(set)
    for (s, d), c in rules.items():
        cap[(s, d)] += c
        adj[s].add(d)
        adj[d].add(s)
    flow = 0
    while True:
        parent = {SRC: None}
        q = deque([SRC])
        while q and DST not in parent:
            u = q.popleft()
            for v in adj[u]:
                if v not in parent and cap[(u, v)] > 0:
                    parent[v] = u
                    q.append(v)
        if DST not in parent:
            return flow
        path, v = [], DST
        while parent[v] is not None:
            path.append((parent[v], v))
            v = parent[v]
        push = min(cap[e] for e in path)
        for u, v in path:
            cap[(u, v)] -= push
            cap[(v, u)] += push
        flow += push


if __name__ == "__main__":
    rules = parse(open(sys.argv[1]).read())
    print(part1(rules))
    print(part2(rules))
