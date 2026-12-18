"""robots.txt as RFC 9309 describes it, with ``*`` and ``$`` (the standard library's parser knows neither)."""

import re
from urllib.parse import quote, unquote


class Robots:
    def __init__(self, text: str, agent: str) -> None:
        self.rules: list[tuple[bool, str]] = []
        self.delay = 0.0
        groups: list[tuple[set[str], list[tuple[str, str]]]] = []
        fresh = True
        for line in text.lstrip("\ufeff").splitlines():
            name, found, value = line.split("#", 1)[0].partition(":")
            name, value = name.strip().lower(), value.strip()
            if not found:
                continue
            if name == "user-agent":
                if fresh or not groups or groups[-1][1]:
                    groups.append((set(), []))
                groups[-1][0].add(value.lower())
                fresh = False
            elif groups:
                groups[-1][1].append((name, value))
        own = [rules for names, rules in groups if any(n != "*" and n in agent.lower() for n in names if n)]
        for name, value in (rule for rules in own or [r for names, r in groups if "*" in names] for rule in rules):
            if name in {"allow", "disallow"} and value:
                self.rules.append((name == "allow", _plain(value)))
            elif name == "crawl-delay" and re.fullmatch(r"\d+(\.\d+)?", value):
                self.delay = float(value)

    def allows(self, path: str) -> bool:
        """The longest rule that fits decides; between equals, the one that allows."""
        fitting = [(len(rule), allow) for allow, rule in self.rules if _fits(rule, _plain(path or "/"))]
        return max(fitting)[1] if fitting else True


def _plain(path: str) -> str:
    return quote(unquote(path), safe="/*$?=&:;,@+!'()~-._")


def _fits(rule: str, path: str) -> bool:
    end = rule.endswith("$")
    pattern = ".*".join(map(re.escape, (rule[:-1] if end else rule).split("*")))
    return bool(re.match(pattern + ("$" if end else ""), path, re.DOTALL))
