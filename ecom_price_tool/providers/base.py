from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..models import Product


class ProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class SearchRequest:
    keyword: str
    limit: int = 20


class Provider(Protocol):
    platform: str

    def search(self, req: SearchRequest) -> list[Product]: ...
