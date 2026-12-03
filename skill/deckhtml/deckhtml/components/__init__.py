"""DeckHTML component library. Importing this package registers every component."""
from .base import REGISTRY, Component, Ctx, Spec  # noqa: F401
from . import charts, population, diagrams, content  # noqa: F401  (registration side effects)

ALIASES = {
    "bar": "bars", "barchart": "bars", "kpi": "kpis", "kpi-strip": "kpis", "comparison": "compare",
    "scorecard": "compare", "population": "waffle", "dots": "waffle", "confusion-matrix": "confusion",
    "cross-validation": "crossval", "cv": "crossval", "architecture": "flow", "process": "flow",
    "diagram": "flow", "er": "erd", "recos": "recommendations", "actions": "recommendations",
    "phone": "device", "mockup": "device", "browser": "device", "frise": "timeline", "roadmap": "gantt",
    "custom-visual": "svg", "custom-svg": "svg", "list": "points", "bullets": "text", "matrix": "matrix2x2",
}


def resolve(name: str) -> str:
    return ALIASES.get(name, name)


def catalog() -> list[dict]:
    """Machine-readable catalog used by docs, the gallery and SKILL.md generation."""
    out = []
    for name, c in REGISTRY.items():
        s = c.spec
        out.append({"name": name, "family": s.family, "p0": s.p0, "variants": s.variants, "numeric": s.numeric,
                    "doc": s.doc, "limits": s.limits, "example": s.example})
    return out
