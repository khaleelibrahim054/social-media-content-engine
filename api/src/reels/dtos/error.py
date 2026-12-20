from reels.dtos.base import CamelModel


class ErrorDto(CamelModel):
    error_key: str
    message: str
