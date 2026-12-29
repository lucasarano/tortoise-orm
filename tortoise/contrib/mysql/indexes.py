from __future__ import annotations

from typing import Any

from pypika_tortoise.terms import Term

from tortoise.indexes import Index


class FullTextIndex(Index):
    INDEX_TYPE = "FULLTEXT"

    def __init__(
        self,
        *expressions: Term,
        fields: tuple[str, ...] | None = None,
        name: str | None = None,
        parser_name: str | None = None,
    ) -> None:
        super().__init__(*expressions, fields=fields, name=name)
        self.parser_name = parser_name
        if parser_name:
            self.extra = f" WITH PARSER {parser_name}"

    def deconstruct(self) -> tuple[str, list[Any], dict[str, Any]]:
        path, args, kwargs = super().deconstruct()
        if self.parser_name:
            kwargs["parser_name"] = self.parser_name
        return path, args, kwargs


class SpatialIndex(Index):
    INDEX_TYPE = "SPATIAL"
