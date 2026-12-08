from collections.abc import Iterable, Callable
from typing import Any, Optional

from .Sugar import ExtensionMethod


@ExtensionMethod(Iterable)
def FirstOrDefault(self, func: Optional[Callable[[Any], bool]] = None, default: Any = None) -> Any:
    """
    Returns the first element of the sequence that satisfies the predicate,
    or `default` if no such element is found (like C# Enumerable.FirstOrDefault).

    Args:
        func (Callable | None): A predicate to test each element. If None, the first element is returned.
        default (Any): The value returned when the sequence is empty or no element matches. Defaults to None.

    Returns:
        Any: The first matching element, or `default`.
    """
    if func is None:
        return next(iter(self), default)
    return next((x for x in self if func(x)), default)
