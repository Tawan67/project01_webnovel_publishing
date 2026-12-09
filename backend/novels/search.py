"""Title search (req_015): split titles and queries into words, then rank matches.

Thai has no spaces between words, so text is segmented with PyThaiNLP (`newmm`, bundled dictionary,
no network). Other text is split on spaces and punctuation by the same call.
"""

import unicodedata

QUERY_MAX_LENGTH = 200
MAX_CANDIDATES = 500  # ranking happens in Python, so it never looks at more novels than this


def _keep(char):
    # Letters (L*), marks (M*, e.g. Thai vowels and tone marks) and numbers (N*) stay; punctuation,
    # symbols and spaces become word breaks.
    return unicodedata.category(char)[0] in "LMN"


def tokenize(text):
    """`"Dark  Magic"` → `["dark", "magic"]`; `"ระบบเวทมนตร์"` → `["ระบบ", "เวทมนตร์"]`. Keeps order and repeats."""
    from pythainlp.tokenize import word_tokenize  # imported on first use: loading the dictionary takes ~1 s

    cleaned = "".join(c if _keep(c) else " " for c in text.casefold())
    return [word for word in word_tokenize(cleaned, engine="newmm", keep_whitespace=False) if word.strip()]


def query_words(query):
    """The query's distinct words, in the order typed."""
    return list(dict.fromkeys(tokenize(query)))


def _shortest_span(positions):
    """Length of the shortest run of title words that holds every word in `positions` (word → its positions)."""
    events = sorted((pos, word) for word, places in positions.items() for pos in places)
    need, seen, best, start = len(positions), {}, None, 0
    for end_pos, word in events:
        seen[word] = seen.get(word, 0) + 1
        while len(seen) == need:
            start_pos, start_word = events[start]
            span = end_pos - start_pos + 1
            best = span if best is None else min(best, span)
            seen[start_word] -= 1
            if not seen[start_word]:
                del seen[start_word]
            start += 1
    return best


def score(words, title_tokens):
    """Sort key, smaller = better: more query words found, then more neighbouring query words in the same
    order, then the found words closer together."""
    positions = {}
    for pos, token in enumerate(title_tokens):
        if token in words:
            positions.setdefault(token, []).append(pos)
    found = [w for w in words if w in positions]
    in_order = sum(
        1 for a, b in zip(found, found[1:]) if positions[a][0] < positions[b][-1]
    )
    return (-len(found), -in_order, _shortest_span(positions) or 0)


def rank(words, novels):
    """`novels` sorted best match first; ties keep their incoming order (stable sort)."""
    return sorted(novels, key=lambda novel: score(words, novel.title_tokens))
