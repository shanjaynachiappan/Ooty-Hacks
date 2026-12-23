"""Shared observation schema. Missing evidence is stored as None with a reason, never filled in."""
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

PAIR_TYPES = ("genuine", "user_declared_same_observation", "synthetic_same_species", "synthetic_conflict", "synthetic_range_shift", "single")


@dataclass
class ModalityResult:
    """Built from the dict returned by ImageClassifier.predict or AudioClassifier.predict."""
    modality: str
    status: str                       # ok | invalid
    predicted_class: Optional[str] = None
    confidence: Optional[float] = None   # closed-set and uncalibrated
    top5: list = field(default_factory=list)
    quality_warnings: list = field(default_factory=list)
    model_version: Optional[str] = None
    open_set_category: Optional[str] = None
    error: Optional[str] = None

    @classmethod
    def from_prediction(cls, p, open_set_category=None):
        keys = ("modality", "status", "predicted_class", "confidence", "top5", "quality_warnings", "model_version", "error")
        return cls(open_set_category=open_set_category, **{k: p.get(k) for k in keys})

    @property
    def usable(self):
        return self.status == "ok" and self.predicted_class is not None


@dataclass
class MetadataField:
    name: str
    original_value: Any
    available: bool
    source: str
    reliability: str                  # reported_unverified | invalid_format | not_available
    missing_status: str               # present | missing | not_collected


@dataclass
class Observation:
    observation_id: str
    image: Optional[ModalityResult] = None
    audio: Optional[ModalityResult] = None
    pair_type: str = "single"
    is_synthetic: bool = False
    provenance: dict = field(default_factory=dict)   # paths, dataset fold, source observation ids
    metadata: list = field(default_factory=list)

    def __post_init__(self):
        if self.pair_type not in PAIR_TYPES:
            raise ValueError("unknown pair_type " + repr(self.pair_type))
        if self.pair_type.startswith("synthetic") != self.is_synthetic:
            raise ValueError("pair_type and is_synthetic disagree")
        if self.pair_type == "genuine":
            a, b = self.provenance.get("image_observation_id"), self.provenance.get("audio_observation_id")
            if a is None or a != b:
                raise ValueError("a genuine pair needs the same source observation id for image and audio")

    def to_dict(self):
        return asdict(self)
