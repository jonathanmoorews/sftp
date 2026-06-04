# sftp

> A small, easy-to-use SFTP helper class for Python using Paramiko.

## Overview

This repository provides `SftpClient`, a lightweight SFTP helper implemented in [sftp.py](sftp.py). It wraps Paramiko SSH/SFTP usage and exposes convenience methods to get and put files (single or batch), with optional ASCII (CRLF/LF) conversion support.

## Features

- Connect using an SSH private key (ECDSA) via credentials provided by an `accountCredentials` helper.
- Download single files or batches with automatic local directory creation.
- Upload files to a remote path.
- Optional ASCII mode: convert line endings between Windows/Unix when transferring.

## Requirements

- Python 3.9+
- paramiko
- accountCredentials (github: jonathanmoorews/accountCredentials)

Install dependencies with pip:

```
pip install paramiko
```

## Files

- [sftp.py](sftp.py): main library implementing `SftpClient`.
- `libs/accountCredentials.py` (expected): a small module that must provide `get_credentials(connection_id)` returning a dict with keys: `connection_str`, `port`, `username`, `key_file`.

## Usage

Import and instantiate the client with a connection id that your `accountCredentials` implementation understands.

Example:

```python
from sftp import SftpClient

client = SftpClient(connection_id='myserver')

# Download a single file
result = client.get_remote_file('/remote/path', 'file.txt', 'local/path', 'file.txt', ascii_mode=False)
print(result)  # 'SUCCESS' or error string

# Download a batch
transfers = [
    {
        'remote_path': '/remote/path',
        'remote_filename': 'file1.txt',
        'local_path': 'local/path',
        'local_filename': 'file1.txt'
    },
]
result = client.get_remote_file_batch(transfers, ascii_mode=True)

# Upload a file
result = client.put_remote_file('/remote/path', 'dest.txt', 'local/path', 'src.txt', ascii_mode=False)
```

## Configuration

Provide credentials via `libs/accountCredentials.get_credentials(connection_id)` that returns a dict similar to:

```python
{
    'connection_str': 'example.com',
    'port': 22,
    'username': 'deploy',
    'key_file': 'C:/keys/id_ecdsa'
}
```

Notes:
- The library uses an ECDSA private key: `paramiko.ECDSAKey.from_private_key_file(key_file)`.
- ASCII mode relies on detecting remote OS by running `uname` / `ver` on the remote host. If detection fails, ASCII conversion may not be applied as expected.

## Error handling

Methods return `'SUCCESS'` on success or a descriptive error string on failure. Exceptions are printed to stdout for debugging.


