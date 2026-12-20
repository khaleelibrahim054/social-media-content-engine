"""`Result[T]` — what service writes return: `Ok(value)` or `Err(error_key)` (a locale key)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Ok[T]:
    value: T


@dataclass(frozen=True, slots=True)
class Err:
    error_key: str


type Result[T] = Ok[T] | Err
