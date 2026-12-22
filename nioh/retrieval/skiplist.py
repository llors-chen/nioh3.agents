"""Ordered posting lists with jump-based intersection."""

from random import Random

_random = Random(42)


class Node:
    def __init__(self, key, height):
        self.key = key
        self.next = [None] * height


class SkipList:
    def __init__(self):
        self.head = Node(-1, 14)
        self.tail = [self.head] * 14
        self.size = 0

    def append(self, key):
        if key <= self.tail[0].key:
            raise ValueError("编号必须严格递增")
        height = 1
        while height < len(self.tail) and _random.getrandbits(1):
            height += 1
        n = Node(key, height)
        for level in range(height):
            self.tail[level].next[level] = n
            self.tail[level] = n
        self.size += 1

    def __iter__(self):
        cur = self.head.next[0]
        while cur:
            yield cur.key
            cur = cur.next[0]

    def seek(self, key):
        cur = self.head
        for level in reversed(range(len(cur.next))):
            while cur.next[level] and cur.next[level].key < key:
                cur = cur.next[level]
        return cur.next[0]


def intersect(lists):
    if not lists:
        return
    first, *others = sorted(lists, key=lambda s: s.size)
    cur = first.head.next[0]
    while cur:
        for other in others:
            match = other.seek(cur.key)
            if not match:
                return
            if match.key != cur.key:
                cur = first.seek(match.key)
                break
        else:
            yield cur.key
            cur = cur.next[0]
