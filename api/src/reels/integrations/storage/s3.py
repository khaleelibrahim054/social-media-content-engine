import asyncio
from typing import Any

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError

from reels.integrations.errors import IntegrationError, StorageNotFoundError

NOT_FOUND_CODES = frozenset({"404", "NoSuchKey", "NotFound"})


class S3Storage:
    """S3-compatible object storage; media is fetched directly through presigned URLs."""

    def __init__(
        self,
        bucket: str,
        region: str,
        endpoint_url: str,
        access_key_id: str,
        secret_access_key: str,
        client: Any = None,
    ) -> None:
        self._bucket = bucket
        self._s3 = client or boto3.client(
            "s3",
            region_name=region or None,
            endpoint_url=endpoint_url or None,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            config=Config(signature_version="s3v4"),
        )

    @staticmethod
    def _check(key: str) -> None:
        if not key or key.startswith("/") or ".." in key:
            raise IntegrationError(f"invalid storage key: {key!r}")

    async def _call(self, key: str, fn: Any, **kwargs: Any) -> Any:
        self._check(key)
        try:
            return await asyncio.to_thread(fn, Bucket=self._bucket, Key=key, **kwargs)
        except ClientError as error:
            code = str(error.response.get("Error", {}).get("Code", ""))
            if code in NOT_FOUND_CODES:
                raise StorageNotFoundError(key) from error
            raise IntegrationError(f"S3 error {code or 'unknown'} for {key}") from error
        except BotoCoreError as error:
            raise IntegrationError(f"S3 is not reachable ({type(error).__name__})") from error

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        await self._call(key, self._s3.put_object, Body=data, ContentType=content_type)

    async def get(self, key: str) -> bytes:
        response = await self._call(key, self._s3.get_object)
        return bytes(await asyncio.to_thread(response["Body"].read))

    async def exists(self, key: str) -> bool:
        try:
            await self._call(key, self._s3.head_object)
        except StorageNotFoundError:
            return False
        return True

    async def signed_url(self, key: str, ttl_sec: int) -> str:
        self._check(key)
        url = self._s3.generate_presigned_url(
            "get_object", Params={"Bucket": self._bucket, "Key": key}, ExpiresIn=ttl_sec
        )
        return str(url)

    async def delete(self, key: str) -> None:
        await self._call(key, self._s3.delete_object)
