from dataclasses import dataclass


@dataclass(frozen=True)
class Button:
    label: str
    data: str | None = None
    url: str | None = None
