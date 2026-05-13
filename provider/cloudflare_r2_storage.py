from typing import Any, Mapping

from botocore.exceptions import ClientError
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from dify_plugin.interfaces.datasource import DatasourceProvider

from utils.cloudflare_r2 import create_r2_client, get_configured_bucket


class CloudflareR2StorageDatasourceProvider(DatasourceProvider):
    def _validate_credentials(self, credentials: Mapping[str, Any]) -> None:
        try:
            configured_bucket = get_configured_bucket(credentials)
            client = create_r2_client(credentials)
            if configured_bucket:
                client.list_objects_v2(Bucket=configured_bucket, MaxKeys=1)
            else:
                client.list_buckets()
        except ValueError as e:
            raise ToolProviderCredentialValidationError(str(e)) from e
        except ClientError as e:
            error = e.response.get("Error", {})
            code = error.get("Code", "Unknown")
            message = error.get("Message", "Unable to validate credentials.")
            raise ToolProviderCredentialValidationError(
                f"Cloudflare R2 credential validation failed: {code}: {message}"
            ) from e
        except Exception as e:
            raise ToolProviderCredentialValidationError(
                "Unable to validate Cloudflare R2 credentials."
            ) from e
