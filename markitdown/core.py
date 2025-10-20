from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple, Type


@dataclass
class Options:
    encoding: str = "utf-8"
    pdf_max_pages: Optional[int] = None
    csv_max_rows: Optional[int] = None
    json_indent: int = 2


@dataclass
class ConversionResult:
    markdown: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class Converter:
    """Abstract base class for all converters."""

    # File suffixes handled by this converter, e.g., (".txt", ".text")
    suffixes: Tuple[str, ...] = tuple()

    def __init__(self, options: Optional[Options] = None) -> None:
        self.options: Options = options or Options()

    def convert(self, path: str) -> ConversionResult:  # pragma: no cover - interface
        raise NotImplementedError


# Global registry mapping normalized suffix -> converter class
_REGISTRY_BY_SUFFIX: Dict[str, Type[Converter]] = {}


def register_converter(cls: Type[Converter]) -> Type[Converter]:
    """Class decorator to register a converter by its suffixes."""
    for suffix in getattr(cls, "suffixes", tuple()):
        if not suffix.startswith("."):
            raise ValueError(f"Suffix '{suffix}' must start with a dot")
        _REGISTRY_BY_SUFFIX[suffix.lower()] = cls
    return cls


def _normalize_suffix(path: str) -> str:
    return Path(path).suffix.lower()


def get_converter_for_path(path: str, options: Optional[Options] = None) -> Converter:
    suffix = _normalize_suffix(path)
    converter_cls = _REGISTRY_BY_SUFFIX.get(suffix)
    if converter_cls is None:
        # Fallback: treat as plain text
        from .converters.txt import TextConverter  # local import to avoid cycles

        converter = TextConverter(options)
        return converter
    return converter_cls(options)


def convert_path(path: str, options: Optional[Options] = None) -> ConversionResult:
    converter = get_converter_for_path(path, options)
    result = converter.convert(path)
    # Ensure some baseline metadata
    result.metadata.setdefault("source_path", str(Path(path).resolve()))
    result.metadata.setdefault("converter", converter.__class__.__name__)
    return result


def supported_suffixes() -> Iterable[str]:
    return tuple(sorted(_REGISTRY_BY_SUFFIX.keys()))
