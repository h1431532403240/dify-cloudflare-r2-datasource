import os
from collections.abc import Generator
from typing import Optional

from dify_plugin.entities.datasource import (
    DatasourceMessage,
    OnlineDriveBrowseFilesRequest,
    OnlineDriveBrowseFilesResponse,
    OnlineDriveDownloadFileRequest,
    OnlineDriveFile,
    OnlineDriveFileBucket,
)
from dify_plugin.interfaces.datasource.online_drive import OnlineDriveDatasource

from utils.cloudflare_r2 import (
    create_r2_client,
    get_configured_bucket,
    normalize_max_keys,
    resolve_mime_type,
)


DOWNLOAD_CHUNK_SIZE = 8 * 1024 * 1024
BLOB_MESSAGE_BATCH_SIZE = 32 * 1024 * 1024


class CloudflareR2StorageDataSource(OnlineDriveDatasource):
    def _browse_files(
        self, request: OnlineDriveBrowseFilesRequest
    ) -> OnlineDriveBrowseFilesResponse:
        credentials = self.runtime.credentials
        bucket_name = request.bucket
        prefix = request.prefix or ""
        max_keys = normalize_max_keys(request.max_keys)
        next_page_parameters = request.next_page_parameters or {}
        configured_bucket = get_configured_bucket(credentials)

        client = create_r2_client(credentials)
        if not bucket_name:
            if configured_bucket:
                file_bucket = OnlineDriveFileBucket(
                    bucket=configured_bucket,
                    files=[],
                    is_truncated=False,
                    next_page_parameters={},
                )
                return OnlineDriveBrowseFilesResponse(result=[file_bucket])

            response = client.list_buckets()
            file_buckets = [
                OnlineDriveFileBucket(
                    bucket=bucket["Name"],
                    files=[],
                    is_truncated=False,
                    next_page_parameters={},
                )
                for bucket in response["Buckets"]
            ]
            return OnlineDriveBrowseFilesResponse(result=file_buckets)
        else:
            if configured_bucket and bucket_name != configured_bucket:
                raise ValueError(
                    "Requested bucket is not allowed by the configured credentials"
                )
            if not next_page_parameters and prefix:
                max_keys = normalize_max_keys(max_keys + 1)
            continuation_token = next_page_parameters.get("continuation_token")
            if continuation_token:
                response = client.list_objects_v2(
                    Bucket=bucket_name,
                    Prefix=prefix,
                    MaxKeys=max_keys,
                    ContinuationToken=continuation_token,
                    Delimiter="/",
                )
            else:
                response = client.list_objects_v2(
                    Bucket=bucket_name,
                    Prefix=prefix,
                    MaxKeys=max_keys,
                    Delimiter="/",
                )
            is_truncated = response.get("IsTruncated", False)
            next_continuation_token = response.get("NextContinuationToken")
            next_page_parameters = (
                {"continuation_token": next_continuation_token}
                if next_continuation_token
                else {}
            )
            files = []
            files.extend(
                [
                    OnlineDriveFile(
                        id=blob["Key"],
                        name=os.path.basename(blob["Key"]),
                        size=blob["Size"],
                        type="file",
                    )
                    for blob in response.get("Contents", [])
                    if blob["Key"] != prefix
                ]
            )
            for common_prefix in response.get("CommonPrefixes", []):
                files.append(
                    OnlineDriveFile(
                        id=common_prefix["Prefix"],
                        name=os.path.basename(common_prefix["Prefix"].rstrip("/")),
                        size=0,
                        type="folder",
                    )
                )
            file_bucket = OnlineDriveFileBucket(
                bucket=bucket_name,
                files=sorted(files, key=lambda x: x.id),
                is_truncated=is_truncated,
                next_page_parameters=next_page_parameters,
            )
            return OnlineDriveBrowseFilesResponse(result=[file_bucket])

    def _download_file(
        self, request: OnlineDriveDownloadFileRequest
    ) -> Generator[DatasourceMessage, None, None]:
        credentials = self.runtime.credentials
        configured_bucket = get_configured_bucket(credentials)
        bucket_name = request.bucket or configured_bucket
        key = request.id

        if not bucket_name:
            raise ValueError("Bucket name not found")
        if configured_bucket and bucket_name != configured_bucket:
            raise ValueError(
                "Requested bucket is not allowed by the configured credentials"
            )
        if not key:
            raise ValueError("File key not found")

        client = create_r2_client(credentials)
        response = client.get_object(Bucket=bucket_name, Key=key)
        total_size = response.get("ContentLength", 0) or 0
        file_name = os.path.basename(key.rstrip("/")) or key
        body = response["Body"]
        buffer = bytearray()
        downloaded_size = 0
        yielded_partial = False
        mime_type = None

        for chunk in body.iter_chunks(chunk_size=DOWNLOAD_CHUNK_SIZE):
            if not chunk:
                continue
            downloaded_size += len(chunk)
            if mime_type is None:
                mime_type = resolve_mime_type(
                    file_name, response.get("ContentType"), chunk
                )

            buffer.extend(chunk)
            if len(buffer) >= BLOB_MESSAGE_BATCH_SIZE and (
                not total_size or downloaded_size < total_size
            ):
                yield self.create_blob_message(
                    bytes(buffer),
                    meta=self._blob_meta(
                        file_name=file_name,
                        mime_type=mime_type,
                        size=len(buffer),
                        total_size=total_size,
                        is_partial=True,
                    ),
                )
                yielded_partial = True
                buffer = bytearray()

        if mime_type is None:
            mime_type = resolve_mime_type(file_name, response.get("ContentType"))

        yield self.create_blob_message(
            bytes(buffer),
            meta=self._blob_meta(
                file_name=file_name,
                mime_type=mime_type,
                size=len(buffer),
                total_size=total_size,
                is_partial=False if yielded_partial else None,
            ),
        )

    def _blob_meta(
        self,
        file_name: str,
        mime_type: str,
        size: int,
        total_size: int,
        is_partial: Optional[bool] = None,
    ) -> dict:
        meta = {
            "file_name": file_name,
            "mime_type": mime_type,
            "size": size,
        }
        if total_size:
            meta["total_size"] = total_size
        if is_partial is not None:
            meta["is_partial"] = is_partial
        return meta
