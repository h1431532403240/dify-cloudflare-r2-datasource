# Cloudflare R2 Storage Datasource Plugin

**Author**: aopstudio
**Version**: 0.0.3
**Type**: datasource

## Introduction

This plugin integrates with Cloudflare R2 Storage, enabling automated access to your R2 buckets and objects. It supports browsing files and folders within R2 buckets and downloading files directly for use in platforms like Dify.

## Features

- **Browse R2 Buckets**: List all available R2 buckets in your Cloudflare account
- **Browse Bucket Contents**: Navigate through folders and files within R2 buckets
- **Download Files**: Retrieve files from R2 buckets for processing
- **MIME Type Fallback**: Infer common MIME types from file extensions when R2 objects do not have Content-Type metadata
- **Large File Streaming**: Download large R2 objects in batches instead of loading the whole file into plugin memory
- **Folder Navigation**: Support for hierarchical folder structure browsing
- **Pagination Support**: Efficiently handle large numbers of files with pagination

## Setup

### Prerequisites

Before using this plugin, you need:
1. An Cloudflare account with active R2 service
2. R2 buckets with the files you want to access
3. Cloudflare credentials with appropriate permissions

### Configuration Steps

1. **Create API token for R2** (if not already exists):
   - Sign in to the [Cloudflare Dash](https://dash.cloudflare.com/)
   - Navigate to R2 object storage
   - Click "Manage API tokens" → "Create User API token"

2. **Set Permissions**:
   - Provide a token name
   - Attach policies that grant R2 access:
     - Use the minimum read permissions required to list buckets, list objects, and read objects
     - Scope the token to the target account and buckets where your Cloudflare plan and policy model allow it
   - Click "Create User API token"

3. **Save Access Keys**:
   - Save the **Access Key ID** and **Secret Access Key** securely

4. **Configure the Plugin in Dify**:
   - **Access Key ID**: Enter the Access Key ID from your Cloudflare API token
   - **Secret Access Key**: Enter the Secret Access Key from your Cloudflare API token
   - **Region Name**: Enter your Cloudflare region (e.g., `wnam`, `enam`, `weur`, `eeur`, `apac`, `auto`)
   - **Account ID**: Enter your Cloudflare Account ID (you can get it from your address bar)
   - **Bucket Name**: Optional. Enter one bucket name to restrict validation, browsing, and downloads to that bucket
   - Click "Save" to store the credentials

## Usage

### Browsing Files

The plugin provides an online drive interface for browsing R2 content:

1. **List Buckets**: When no bucket is specified, the plugin lists all available R2 buckets
2. **Browse Bucket Contents**: Select a bucket to view its files and folders
3. **Navigate Folders**: Click on folders to browse their contents
4. **Pagination**: Use pagination controls for buckets with many files

### Downloading Files

To download a file:
1. Browse to the desired file
2. Select the file for download
3. The plugin retrieves the file content and metadata

## Supported Operations

| Operation | Description |
|-----------|-------------|
| List Buckets | View all R2 buckets in your Cloudflare account |
| Browse Files | Navigate through files and folders in a bucket |
| Download File | Retrieve file content from R2 |
| Pagination | Handle large file lists with continuation tokens |

## Security Considerations

- **Credentials**: Store your Cloudflare credentials securely and never share them
- **Permissions**: Use the principle of least privilege - grant only necessary R2 permissions
- **Region**: Ensure you're using the correct Cloudflare region for your buckets
- **Encryption**: Consider using R2 server-side encryption for sensitive data

## Troubleshooting

### Common Issues

1. **"Credentials not found" error**:
   - Verify that Access Key ID and Secret Access Key are correctly configured

2. **"Access Denied" error**:
   - Verify the bucket policy allows access from your API token

3. **"Bucket not found" error**:
   - Check that the bucket name is correct
   - Ensure the bucket exists in the specified region

4. **Region connectivity issues**:
   - Verify the region name is correct (e.g., `auto`)
   - Ensure the bucket exists in the specified region

5. **Import fails when files do not have Content-Type metadata**:
   - This plugin infers MIME types from common file extensions before falling back to `application/octet-stream`
   - If a file type is still rejected by Dify, set the object's Content-Type metadata in R2 or use a Dify-supported file extension

## Cloudflare Regions

Common Cloudflare R2 regions include:
- `wnam` (Western North America)
- `enam` (Eastern North America)
- `weur` (Western Europe)
- `eeur` (Eastern Europe)
- `apac` (Asia-Pacific)
- `auto`

## Privacy

Please refer to the [Privacy Policy](PRIVACY.md) for information on how your data is handled when using this plugin.

## Support

For issues or questions:
- Contact: [wrsnrtt@gmail.com](mailto:wrsnrtt@gmail.com)
- Repository: [https://github.com/aopstudio/dify-cloudflare-r2-datasource](https://github.com/aopstudio/dify-cloudflare-r2-datasource)

Last updated: September 2025
