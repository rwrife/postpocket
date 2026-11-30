"""Create a portable tar archive without extracting untrusted archives."""

import io
import tarfile
from pathlib import Path


def archive_directory(source: Path) -> bytes:
    if source.is_symlink():
        raise ValueError("a folder input cannot be a symbolic link")
    root_name = source.resolve().name
    if not root_name:
        raise ValueError("cannot pack a filesystem root")

    def normalize(info: tarfile.TarInfo) -> tarfile.TarInfo:
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        info.mtime = 0
        return info

    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.PAX_FORMAT) as tar:
        tar.add(source, arcname=root_name, recursive=True, filter=normalize)
    return output.getvalue()
