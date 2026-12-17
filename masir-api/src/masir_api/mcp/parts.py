"""A long list comes in parts, and every answer says which rows it holds and how to get the others."""

import typing
from typing import Annotated, Any

from pydantic import Field

from masir_api.mcp.money import in_words

ROWS = 20  # what one answer lists
SECRET = frozenset({"token", "join_code"})  # never in an answer
Part = Annotated[int, Field(ge=1, le=500, description=f"Long lists come {ROWS} rows at a time: 2 gives rows 21 to 40")]


def rows_of(first: int, count: int, total: int) -> str:
    """``first`` counts from 0."""
    return f"{first + 1}-{first + count} of {total}" if count else f"0 of {total}"


def page_of(part: int, size: int, count: int, total: int) -> dict[str, Any]:
    """For a search that reads one page of ``size`` rows and knows how many there are."""
    first = (part - 1) * size
    more = {"more": f"Call again with part {part + 1}."} if count and first + count < total else {}
    return {"total": total, "shown": rows_of(first, count, total), **more}


def has_list(model: Any, seen: set[Any] | None = None) -> bool:
    """Whether an answer of this type can hold a list."""
    seen = set() if seen is None else seen
    if model is Any or (typing.get_origin(model) or model) in (list, dict):
        return True
    if model in seen:
        return False
    seen.add(model)
    fields = getattr(model, "model_fields", {}).values()
    return any(has_list(one, seen) for one in (*typing.get_args(model), *(field.annotation for field in fields)))


class View:
    """An answer without secrets, a price also in words, and one ``part`` of a long list. ``cuts`` says of each list
    that was cut which rows these are, ``more`` whether there are others."""

    def __init__(self, part: int = 1) -> None:
        self._part = part
        self.cuts: dict[str, str] = {}
        self.more = False

    def of(self, value: Any, name: str = "", *, inside: bool = False) -> Any:
        """``inside``: a row of a list that was cut. What it holds is given whole."""
        if isinstance(value, dict):
            kept = {
                key: self.of(item, f"{name}.{key}" if name else key, inside=inside)
                for key, item in value.items()
                if key not in SECRET
            }
            return kept | {"price_in_words": in_words(price)} if (price := value.get("price_toman")) else kept
        if isinstance(value, list):
            if (total := len(value)) > ROWS and not inside:
                first = (self._part - 1) * ROWS
                value = value[first : first + ROWS]
                self.cuts[name or "list"] = rows_of(first, len(value), total)
                self.more = self.more or (bool(value) and first + ROWS < total)
                inside = True
            return [self.of(item, f"{name}[{place}]", inside=inside) for place, item in enumerate(value)]
        return value
