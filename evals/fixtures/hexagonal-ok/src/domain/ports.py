from __future__ import annotations

from abc import ABC, abstractmethod

from .order import Order


class OrderRepository(ABC):
    @abstractmethod
    def get(self, order_id: str) -> Order:
        raise NotImplementedError

    @abstractmethod
    def save(self, order: Order) -> None:
        raise NotImplementedError


class IdGenerator(ABC):
    @abstractmethod
    def next_id(self) -> str:
        raise NotImplementedError
