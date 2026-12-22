"""Deduplicate relations, retaining a source for each assertion."""


class Graph:
    def __init__(self, docs):
        self.edges = {}
        for d in docs:
            for triple in d["edges"]:
                self.edges.setdefault(tuple(triple), (d["title"], d["url"]))

    def lookup(self, query, limit=30):
        q = query.casefold()
        results = []
        for (left, rel, right), (title, url) in self.edges.items():
            if q in left.casefold() or q in right.casefold() or q in rel.casefold():
                results.append(
                    {"left": left, "relation": rel, "right": right, "title": title, "url": url}
                )
        results.sort(
            key=lambda r: (
                q not in (r["left"].casefold(), r["right"].casefold()),
                not r["left"].casefold().startswith(q + "（"),
                r["left"],
                r["right"],
            )
        )
        return results[:limit]
