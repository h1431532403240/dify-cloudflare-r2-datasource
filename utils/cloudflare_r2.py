import mimetypes
import re
from typing import Any, Mapping, Optional, TypedDict

_ACCOUNT_ID_PATTERN = re.compile(r"^[a-f0-9]{32}$", re.IGNORECASE)
_REGION_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
_BUCKET_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,253}[A-Za-z0-9]$")
_GENERIC_MIME_TYPES = {"", "application/octet-stream", "binary/octet-stream"}

mimetypes.add_type("text/markdown", ".md")
mimetypes.add_type("text/markdown", ".markdown")


class CloudflareR2Credentials(TypedDict, total=False):
    secret_access_key: str
    access_key_id: str
    region_name: str
    account_id: str
    bucket_name: str


def _required_string(credentials: Mapping[str, Any], key: str, label: str) -> str:
    value = credentials.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is required.")
    return value.strip()


def validate_r2_credentials(credentials: Optional[Mapping[str, Any]]) -> CloudflareR2Credentials:
    if not credentials:
        raise ValueError("Cloudflare R2 Storage credentials are required.")

    secret_access_key = _required_string(
        credentials, "secret_access_key", "Cloudflare R2 Storage secret access key"
    )
    access_key_id = _required_string(
        credentials, "access_key_id", "Cloudflare R2 Storage access key"
    )
    region_name = _required_string(
        credentials, "region_name", "Cloudflare R2 Storage region"
    )
    account_id = _required_string(credentials, "account_id", "Cloudflare Account ID").lower()

    if not _ACCOUNT_ID_PATTERN.fullmatch(account_id):
        raise ValueError("Cloudflare Account ID must be a 32-character hexadecimal value.")
    if not _REGION_NAME_PATTERN.fullmatch(region_name):
        raise ValueError("Cloudflare R2 Storage region contains invalid characters.")

    validated = {
        "secret_access_key": secret_access_key,
        "access_key_id": access_key_id,
        "region_name": region_name,
        "account_id": account_id,
    }
    bucket_name = get_configured_bucket(credentials)
    if bucket_name:
        validated["bucket_name"] = bucket_name
    return validated


def get_configured_bucket(credentials: Optional[Mapping[str, Any]]) -> Optional[str]:
    if not credentials:
        return None

    value = credentials.get("bucket_name")
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Cloudflare R2 bucket name must be a string.")

    bucket_name = value.strip()
    if not bucket_name:
        return None
    if not _BUCKET_NAME_PATTERN.fullmatch(bucket_name):
        raise ValueError("Cloudflare R2 bucket name contains invalid characters.")
    return bucket_name


def create_r2_client(credentials: Optional[Mapping[str, Any]]):
    import boto3
    from botocore.client import Config

    validated = validate_r2_credentials(credentials)
    config = Config(
        connect_timeout=10,
        read_timeout=60,
        retries={"max_attempts": 3, "mode": "standard"},
        s3={"addressing_style": "path"},
    )
    return boto3.client(
        "s3",
        aws_secret_access_key=validated["secret_access_key"],
        aws_access_key_id=validated["access_key_id"],
        endpoint_url=f"https://{validated['account_id']}.r2.cloudflarestorage.com",
        region_name=validated["region_name"],
        config=config,
    )


def normalize_max_keys(value: Any, default: int = 100, maximum: int = 1000) -> int:
    try:
        max_keys = int(value or default)
    except (TypeError, ValueError):
        max_keys = default
    return max(1, min(max_keys, maximum))


def resolve_mime_type(
    file_name: str, content_type: Optional[str], sample: Optional[bytes] = None
) -> str:
    normalized_content_type = (content_type or "").split(";", 1)[0].strip().lower()
    if content_type and normalized_content_type not in _GENERIC_MIME_TYPES:
        return content_type.strip()

    guessed_type, _ = mimetypes.guess_type(file_name)
    if guessed_type:
        return guessed_type

    if sample:
        if sample.startswith(b"%PDF"):
            return "application/pdf"
        if sample.startswith(b"PK\x03\x04"):
            return "application/zip"
        stripped_sample = sample.lstrip()
        if stripped_sample.startswith((b"{", b"[")):
            return "application/json"
        if stripped_sample.startswith(b"<"):
            return "application/xml"
        if b"\x00" not in sample:
            try:
                sample.decode("utf-8")
                return "text/plain"
            except UnicodeDecodeError:
                pass

    return "application/octet-stream"
