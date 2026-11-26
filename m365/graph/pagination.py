"""OData pagination helper."""

from __future__ import annotations

from typing import Any, Callable, Iterator

from .errors import GraphError, GraphErrorKind


def paginate(
    fetch_page: Callable[[str | None], dict[str, Any]],
    *,
    value_key: str = "value",
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    next_link: str | None = None
    pages = 0
    while True:
        pages += 1
        if pages > 100:
            raise GraphError(GraphErrorKind.PAGINATION_FAILED, "pagination exceeded max pages")
        try:
            payload = fetch_page(next_link)
        except Exception as exc:
            raise GraphError(GraphErrorKind.PAGINATION_FAILED, str(exc)) from exc
        batch = payload.get(value_key, [])
        if isinstance(batch, list):
            results.extend(batch)
        next_link = payload.get("@odata.nextLink")
        if not next_link:
            break
    return results


def iter_pages(
    fetch_page: Callable[[str | None], dict[str, Any]],
    *,
    value_key: str = "value",
) -> Iterator[list[dict[str, Any]]]:
    next_link: str | None = None
    while True:
        payload = fetch_page(next_link)
        yield payload.get(value_key, [])
        next_link = payload.get("@odata.nextLink")
        if not next_link:
            break