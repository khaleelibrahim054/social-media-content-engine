from enum import StrEnum


class StorageBackend(StrEnum):
    LOCAL = "local"
    S3 = "s3"


LABELS: dict[StorageBackend, str] = {
    StorageBackend.LOCAL: "enum.storage_backend.local",
    StorageBackend.S3: "enum.storage_backend.s3",
}
