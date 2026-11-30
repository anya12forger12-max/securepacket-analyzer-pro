"""Path-containment helpers for data that originates outside the app.

Backup archives, shared workspace files and plugin manifests all contain
strings that are turned into filesystem paths. Those strings must never be
able to escape the directory they belong to: a ``../`` component in a shared
file would otherwise turn an import or restore into an arbitrary write.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

_COMPONENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,127}$")
_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$")
_DANGEROUS = {"", ".", ".."}


def is_safe_component(value: object) -> bool:
    """Return *True* when *value* is one safe path component.

    Separators, drive letters, NUL bytes and dot segments are rejected, so a
    validated value cannot become ``..`` or an absolute path when joined to a
    trusted base directory.
    """
    if not isinstance(value, str) or not value:
        return False
    if any(char in value for char in ("/", "\\", "\x00")):
        return False
    if value in _DANGEROUS or ".." in value:
        return False
    return bool(_COMPONENT_RE.fullmatch(value))


def is_safe_identifier(value: object) -> bool:
    """Return *True* for a plugin id / Python module name component."""
    if not isinstance(value, str) or not value:
        return False
    if any(char in value for char in ("/", "\\", "\x00", ".")):
        return False
    return bool(_IDENTIFIER_RE.fullmatch(value))


def contained_path(base: Path, relative: str) -> Path | None:
    """Resolve *relative* under *base*, or return *None* if it escapes.

    Nested paths such as ``subdir/file.json`` are allowed; absolute paths,
    backslashes, dot segments, drive letters and symlinked parents that point
    outside *base* are not.
    """
    normalized = relative.replace("\\", "/")
    if "\x00" in normalized or normalized.startswith("/"):
        return None
    parts = normalized.split("/")
    if any(part in _DANGEROUS or ".." in part for part in parts):
        return None
    if ":" in parts[0]:
        return None

    root = base.resolve()
    candidate = root.joinpath(*parts).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate
