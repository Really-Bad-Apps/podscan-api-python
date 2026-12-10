"""Audience demographics and GARM brand safety for podcasts and episodes.

GET /podcasts/{podcast}/demographics aggregates recent episodes (Premium+).
GET /episodes/{episode}/demographics wraps one episode's estimate in
"demographics" and adds a *_reason explanation per headline field.
GET /podcasts/{podcast}/brand-safety: categories are from the most recent
assessed episode; aggregation covers the last 10 assessed episodes.
GET /episodes/{episode}/brand-safety: one episode's assessment.
All of these are Podscan's model estimates, not measured audience data.
"""

from dataclasses import dataclass, field
from typing import Any

from podscan_api.models._parse import (
    as_dict,
    as_list,
    get_float,
    get_int,
    get_str,
    get_str_list,
    get_timestamp,
)


@dataclass(frozen=True)
class Share:
    """One bucket of a distribution: label is the age band, region, industry or
    family status, depending on the list it came from."""

    label: str
    percentage: float | None = None


@dataclass(frozen=True)
class AgeGenderShare:
    age: str
    gender: str
    percentage: float | None = None


@dataclass(frozen=True)
class TechnologyAdoption:
    profile: str | None = None
    confidence_score: float | None = None
    reasoning: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "TechnologyAdoption":
        values = as_dict(data)
        return cls(
            profile=get_str(values, "profile"),
            confidence_score=get_float(values, "confidence_score"),
            reasoning=get_str(values, "reasoning"),
        )


@dataclass(frozen=True)
class IdeologicalLeaning:
    spectrum: str | None = None
    polarization_level: str | None = None
    confidence_score: float | None = None
    reasoning: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "IdeologicalLeaning":
        values = as_dict(data)
        return cls(
            spectrum=get_str(values, "spectrum"),
            polarization_level=get_str(values, "polarization_level"),
            confidence_score=get_float(values, "confidence_score"),
            reasoning=get_str(values, "reasoning"),
        )


@dataclass(frozen=True)
class LivingEnvironment:
    """Percentages of the audience by setting."""

    urban: float | None = None
    suburban: float | None = None
    rural: float | None = None
    confidence_score: float | None = None
    reasoning: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "LivingEnvironment":
        values = as_dict(data)
        return cls(
            urban=get_float(values, "urban"),
            suburban=get_float(values, "suburban"),
            rural=get_float(values, "rural"),
            confidence_score=get_float(values, "confidence_score"),
            reasoning=get_str(values, "reasoning"),
        )


@dataclass(frozen=True)
class BrandRelationship:
    loyalty_level: str | None = None
    price_sensitivity: str | None = None
    brand_switching_frequency: str | None = None
    advocacy_potential: str | None = None
    reasoning: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "BrandRelationship":
        values = as_dict(data)
        return cls(
            loyalty_level=get_str(values, "loyalty_level"),
            price_sensitivity=get_str(values, "price_sensitivity"),
            brand_switching_frequency=get_str(values, "brand_switching_frequency"),
            advocacy_potential=get_str(values, "advocacy_potential"),
            reasoning=get_str(values, "reasoning"),
        )


@dataclass(frozen=True)
class ContentHabits:
    content_frequency: str | None = None
    primary_platforms: list[str] = field(default_factory=list)
    preferred_formats: list[str] = field(default_factory=list)
    consumption_context: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Any) -> "ContentHabits":
        values = as_dict(data)
        return cls(
            content_frequency=get_str(values, "content_frequency"),
            primary_platforms=get_str_list(values, "primary_platforms"),
            preferred_formats=get_str_list(values, "preferred_formats"),
            consumption_context=get_str_list(values, "consumption_context"),
        )


def parse_shares(value: Any, label_key: str) -> list[Share]:
    shares: list[Share] = []
    for item in as_list(value):
        values = as_dict(item)
        label = get_str(values, label_key)
        if label is not None:
            shares.append(Share(label=label, percentage=get_float(values, "percentage")))
    return shares


def parse_age_gender(value: Any) -> list[AgeGenderShare]:
    shares: list[AgeGenderShare] = []
    for item in as_list(value):
        values = as_dict(item)
        age = get_str(values, "age")
        gender = get_str(values, "gender")
        if age is not None and gender is not None:
            shares.append(
                AgeGenderShare(age=age, gender=gender, percentage=get_float(values, "percentage"))
            )
    return shares


@dataclass(frozen=True)
class HeadlineReasons:
    """Why each headline estimate was chosen. Only episode demographics carry these."""

    age: str | None = None
    gender_skew: str | None = None
    purchasing_power: str | None = None
    education_level: str | None = None
    engagement_level: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HeadlineReasons":
        return cls(
            age=get_str(data, "age_reason"),
            gender_skew=get_str(data, "gender_skew_reason"),
            purchasing_power=get_str(data, "purchasing_power_reason"),
            education_level=get_str(data, "education_level_reason"),
            engagement_level=get_str(data, "engagement_level_reason"),
        )


@dataclass(frozen=True)
class Demographics:
    """Estimated audience profile. episodes_analyzed and total_episodes are set
    for podcasts only; reasons are filled for episodes only."""

    age: str | None = None
    gender_skew: str | None = None
    purchasing_power: str | None = None
    education_level: str | None = None
    engagement_level: str | None = None
    episodes_analyzed: int | None = None
    total_episodes: int | None = None
    reasons: HeadlineReasons = field(default_factory=HeadlineReasons)
    age_distribution: list[Share] = field(default_factory=list)
    age_gender_distribution: list[AgeGenderShare] = field(default_factory=list)
    geographic_distribution: list[Share] = field(default_factory=list)
    professional_industry: list[Share] = field(default_factory=list)
    family_status_distribution: list[Share] = field(default_factory=list)
    technology_adoption: TechnologyAdoption = field(default_factory=TechnologyAdoption)
    ideological_leaning: IdeologicalLeaning = field(default_factory=IdeologicalLeaning)
    living_environment: LivingEnvironment = field(default_factory=LivingEnvironment)
    brand_relationship: BrandRelationship = field(default_factory=BrandRelationship)
    content_habits: ContentHabits = field(default_factory=ContentHabits)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Demographics":
        return cls(
            age=get_str(data, "age"),
            gender_skew=get_str(data, "gender_skew"),
            purchasing_power=get_str(data, "purchasing_power"),
            education_level=get_str(data, "education_level"),
            engagement_level=get_str(data, "engagement_level"),
            episodes_analyzed=get_int(data, "episodes_analyzed"),
            total_episodes=get_int(data, "total_episodes"),
            reasons=HeadlineReasons.from_dict(data),
            age_distribution=parse_shares(data.get("age_distribution"), "age"),
            age_gender_distribution=parse_age_gender(data.get("age_gender_distribution")),
            geographic_distribution=parse_shares(data.get("geographic_distribution"), "region"),
            professional_industry=parse_shares(data.get("professional_industry"), "industry"),
            family_status_distribution=parse_shares(
                data.get("family_status_distribution"), "status"
            ),
            technology_adoption=TechnologyAdoption.from_dict(data.get("technology_adoption")),
            ideological_leaning=IdeologicalLeaning.from_dict(data.get("ideological_leaning")),
            living_environment=LivingEnvironment.from_dict(data.get("living_environment")),
            brand_relationship=BrandRelationship.from_dict(data.get("brand_relationship")),
            content_habits=ContentHabits.from_dict(data.get("content_habits")),
            raw=data,
        )


@dataclass(frozen=True)
class BrandSafetyCategory:
    """One GARM category. excerpts and timestamps (HH:MM:SS into the episode) are
    empty when Podscan found no evidence."""

    name: str
    risk_level: str | None = None
    reasoning: str | None = None
    excerpts: list[str] = field(default_factory=list)
    timestamps: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Any) -> "BrandSafetyCategory":
        values = as_dict(data)
        evidence = as_dict(values.get("evidence"))
        return cls(
            name=get_str(values, "name") or "",
            risk_level=get_str(values, "risk_level"),
            reasoning=get_str(values, "reasoning"),
            excerpts=get_str_list(evidence, "excerpts"),
            timestamps=get_str_list(evidence, "timestamps"),
        )


def parse_categories(value: Any) -> list[BrandSafetyCategory]:
    categories: list[BrandSafetyCategory] = []
    for item in as_list(value):
        categories.append(BrandSafetyCategory.from_dict(item))
    return categories


@dataclass(frozen=True)
class RiskCount:
    risk_level: str
    episode_count: int


@dataclass(frozen=True)
class RiskAggregation:
    """Summary over the podcast's recently assessed episodes."""

    episode_count: int | None = None
    max_risk_level: str | None = None
    most_common_recommendation: str | None = None
    risk_distribution: list[RiskCount] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Any) -> "RiskAggregation":
        values = as_dict(data)
        distribution: list[RiskCount] = []
        counts = as_dict(values.get("risk_distribution"))
        for level in counts:
            count = get_int(counts, level)
            if count is not None:
                distribution.append(RiskCount(risk_level=level, episode_count=count))
        return cls(
            episode_count=get_int(values, "episode_count"),
            max_risk_level=get_str(values, "max_risk_level"),
            most_common_recommendation=get_str(values, "most_common_recommendation"),
            risk_distribution=distribution,
        )


@dataclass(frozen=True)
class PodcastBrandSafety:
    podcast_id: str
    podcast_name: str | None = None
    framework: str | None = None
    aggregation: RiskAggregation = field(default_factory=RiskAggregation)
    categories: list[BrandSafetyCategory] = field(default_factory=list)
    note: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PodcastBrandSafety":
        return cls(
            podcast_id=get_str(data, "podcast_id") or "",
            podcast_name=get_str(data, "podcast_name"),
            framework=get_str(data, "framework"),
            aggregation=RiskAggregation.from_dict(data.get("aggregation")),
            categories=parse_categories(data.get("categories")),
            note=get_str(data, "note"),
            raw=data,
        )


@dataclass(frozen=True)
class BrandSafetyAssessment:
    """Overall verdict, e.g. advertiser_recommendation "safe_with_caution"."""

    risk_level: str | None = None
    reasoning: str | None = None
    advertiser_recommendation: str | None = None
    advertiser_reasoning: str | None = None

    @classmethod
    def from_dict(cls, data: Any) -> "BrandSafetyAssessment":
        values = as_dict(data)
        return cls(
            risk_level=get_str(values, "risk_level"),
            reasoning=get_str(values, "reasoning"),
            advertiser_recommendation=get_str(values, "advertiser_recommendation"),
            advertiser_reasoning=get_str(values, "advertiser_reasoning"),
        )


@dataclass(frozen=True)
class EpisodeBrandSafety:
    episode_id: str
    episode_title: str | None = None
    podcast_id: str | None = None
    podcast_name: str | None = None
    framework: str | None = None
    overall: BrandSafetyAssessment = field(default_factory=BrandSafetyAssessment)
    categories: list[BrandSafetyCategory] = field(default_factory=list)
    assessed_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EpisodeBrandSafety":
        return cls(
            episode_id=get_str(data, "episode_id") or "",
            episode_title=get_str(data, "episode_title"),
            podcast_id=get_str(data, "podcast_id"),
            podcast_name=get_str(data, "podcast_name"),
            framework=get_str(data, "framework"),
            overall=BrandSafetyAssessment.from_dict(data.get("overall_assessment")),
            categories=parse_categories(data.get("categories")),
            assessed_at=get_timestamp(data, "assessed_at"),
            raw=data,
        )
