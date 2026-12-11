"""Checks that what the model quotes really exists in the source text."""
import re


def words(text: str) -> list:
    found = re.findall(r"[a-z0-9+#.]+", text.lower().replace(",", ""))
    return [w.rstrip(".") for w in found if w.rstrip(".")]


def quote_in(quote: str, source: str) -> bool:
    """True only if the quote's words appear in the source, whole and in order."""
    q = " ".join(words(quote))
    if len(q) < 3:
        return False
    return f" {q} " in f" {' '.join(words(source))} "


def numbers_in(quote: str, *values: float) -> bool:
    """True if every value is literally written in the quote."""
    found = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", quote)}
    return all(float(v) in found for v in values)
