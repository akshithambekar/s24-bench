"""Compare modeled fills to timestamped external quotes when supplied.

The repository's current OHLC candles are not quote observations. Synthetic
fixtures used in tests are explicitly labeled and must not be reported as live
or historical calibration.
"""

from decimal import Decimal


def compare_quotes(fills, quotes):
    """Compare fills to exact-time, exact-size quote observations.

    Each row has ``time``, ``size`` and ``price``. Quotes can optionally include
    ``source``. No nearest-time matching is done: stale or missing quotes are
    reported as unmatched rather than silently treated as executable.
    """
    indexed = {}
    for quote in quotes:
        key = (int(quote["time"]), Decimal(str(quote["size"])))
        if key in indexed:
            raise ValueError("Duplicate quote timestamp and size")
        indexed[key] = quote

    comparisons = []
    for fill in fills:
        key = (int(fill["time"]), Decimal(str(fill["size"])))
        quote = indexed.get(key)
        if quote is None:
            comparisons.append({"time": key[0], "size": str(key[1]), "matched": False})
            continue
        model_price = Decimal(str(fill["price"]))
        quote_price = Decimal(str(quote["price"]))
        error = model_price - quote_price
        comparisons.append({"time": key[0], "size": str(key[1]), "matched": True,
                            "model_price": str(model_price), "quote_price": str(quote_price),
                            "price_error": str(error),
                            "relative_error": str(error / quote_price),
                            "source": quote.get("source")})
    matched = [row for row in comparisons if row["matched"]]
    mae = (sum(abs(Decimal(row["price_error"])) for row in matched) / len(matched)
           if matched else None)
    return {"comparisons": comparisons, "matched": len(matched),
            "unmatched": len(comparisons) - len(matched),
            "mean_absolute_price_error": str(mae) if mae is not None else None}
