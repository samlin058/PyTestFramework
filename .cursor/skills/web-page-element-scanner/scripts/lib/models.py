from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ElementRecord:
    element_id: str
    tag: str
    element_type: str
    region: str
    name_zh: str
    key: str
    text: str = ""
    aria_label: str = ""
    aria_labelledby: str = ""
    aria_role: str = ""
    placeholder: str = ""
    title: str = ""
    id_attr: str = ""
    class_name: str = ""
    name_attr: str = ""
    href: str = ""
    type_attr: str = ""
    tabindex: str = ""
    test_id: str = ""
    xpath: str = ""
    css_path: str = ""
    bbox: dict[str, float] = field(default_factory=dict)
    visible: bool = True
    occluded: bool = False
    in_iframe: bool = False
    iframe_selector: str = ""
    in_shadow: bool = False
    parent_text: str = ""
    parent_tag: str = ""
    depth: int = 0
    pending_confirm: bool = False
    candidate_locators: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ElementRecord:
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class ScanInventory:
    url: str
    final_url: str
    title: str
    scanned_at: str
    page_stable: bool
    stability_notes: list[str] = field(default_factory=list)
    scan_warnings: list[str] = field(default_factory=list)
    elements: list[ElementRecord] = field(default_factory=list)
    type_counts: dict[str, int] = field(default_factory=dict)
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "final_url": self.final_url,
            "title": self.title,
            "scanned_at": self.scanned_at,
            "page_stable": self.page_stable,
            "stability_notes": self.stability_notes,
            "scan_warnings": self.scan_warnings,
            "elements": [e.to_dict() for e in self.elements],
            "type_counts": self.type_counts,
            "meta": self.meta,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScanInventory:
        elements = [ElementRecord.from_dict(e) for e in data.get("elements") or []]
        return cls(
            url=data.get("url", ""),
            final_url=data.get("final_url", ""),
            title=data.get("title", ""),
            scanned_at=data.get("scanned_at", ""),
            page_stable=bool(data.get("page_stable", False)),
            stability_notes=list(data.get("stability_notes") or []),
            scan_warnings=list(data.get("scan_warnings") or []),
            elements=elements,
            type_counts=dict(data.get("type_counts") or {}),
            meta=dict(data.get("meta") or {}),
        )


@dataclass
class ValidationResult:
    element_id: str
    key: str
    locator: str | None
    quality: str  # A/B/C/D/F
    status: str  # passed / ambiguous / failed / skipped
    match_count: int = 0
    identity_ok: bool = False
    message: str = ""
    suggestions: list[str] = field(default_factory=list)
    tried: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ValidationResult:
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})
