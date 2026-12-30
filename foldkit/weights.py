from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Sequence


class WeightMetadataError(ValueError):
    """Raised when theme metadata is not safe to rewrite."""


def opendiy_local_id(path: Path) -> str:
    """Derive the stable theme ID OpenDIYFont assigns to a font's contents."""
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    font_hash = digest.hexdigest()
    derived = hashlib.sha1(f"opendiyfont:{font_hash}".encode("ascii")).hexdigest()
    return f"{derived[:8]}-{derived[8:12]}-{derived[12:16]}-{derived[16:20]}-{derived[20:32]}"


def weight_declaration(weights: Sequence[int]) -> str:
    """Return ThemeManager's comma-separated list of available weights."""
    values = sorted(set(int(value) for value in weights))
    if not values or any(value < 1 or value > 1000 for value in values):
        raise WeightMetadataError("字重取值必须在 1–1000 之间。")
    return ",".join(str(value) for value in values)


def patch_metadata(raw: bytes | str, local_id: str, weights: Sequence[int]) -> tuple[bytes, bool]:
    """Declare the variable font's weights in one OpenDIYFont resource sidecar.

    Only `fontWeight` is changed. OpenDIYFont's fixed rights template, hashes,
    content paths and previews must remain untouched.
    """
    target = weight_declaration(weights)
    try:
        metadata: Any = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise WeightMetadataError("字体元数据不是有效的 UTF-8 JSON，已停止修改。") from exc
    if not isinstance(metadata, dict):
        raise WeightMetadataError("字体元数据格式不符合预期，已停止修改。")
    if metadata.get("localId") != local_id:
        raise WeightMetadataError("字体元数据的资源 ID 不匹配，已停止修改。")
    descriptions = metadata.get("descriptions")
    if not isinstance(descriptions, dict):
        raise WeightMetadataError("无法确认这条字体资源由 OpenDIYFont 创建，已停止修改。")
    if "OpenDIYFont" not in str(descriptions.get("fallback", "")):
        raise WeightMetadataError("这条字体资源不是 OpenDIYFont 创建的，FoldKit 不会修改它。")
    current = metadata.get("fontWeight")
    if current is not None and not isinstance(current, str):
        raise WeightMetadataError("字体元数据的字重字段格式异常，已停止修改。")
    changed = current != target
    metadata["fontWeight"] = target
    payload = json.dumps(metadata, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return payload, changed
