"""Contracts for the fixed-layout CMS and synthetic consultation workflow."""
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import MediaKey


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class SiteSettings(StrictModel):
    brand: str = Field(default="FORM & FIELD", min_length=1, max_length=60)
    heroEyebrow: str = Field(default="A considered way to live / 01", min_length=1, max_length=80)
    heroTitle: str = Field(default="Spaces for\nwhat's next.", min_length=1, max_length=100)
    heroDescription: str = Field(default="Discover a collection of thoughtfully imagined homes and urban destinations.", min_length=1, max_length=300)
    heroButton: str = Field(default="Explore properties", min_length=1, max_length=40)
    heroImage: MediaKey = "hero"
    collectionEyebrow: str = Field(default="The collection", min_length=1, max_length=80)
    collectionTitle: str = Field(default="Featured properties", min_length=1, max_length=80)
    collectionTagline: str = Field(default="Spaces imagined around the way we live.", min_length=1, max_length=120)
    collectionDescription: str = Field(default="A collection of imagined places, each with its own character.", min_length=1, max_length=240)
    consultationEyebrow: str = Field(default="A conversation / 02", min_length=1, max_length=80)
    consultationTitle: str = Field(default="Every space begins with a story.", min_length=1, max_length=100)
    consultationDescription: str = Field(default="Explore our fictional collection through a sample consultation.", min_length=1, max_length=240)
    sectionOrder: Literal["collection-first", "consultation-first"] = "collection-first"
    heroPreviews: Literal["show", "hide"] = "show"
    collectionArtwork: Literal["show", "hide"] = "show"
    footer: str = Field(default="Fictional brand · Independent CMS portfolio project", min_length=1, max_length=160)


class TrackingSettings(StrictModel):
    ga4: str = Field(default="", max_length=40)
    googleAds: str = Field(default="", max_length=40)
    metaPixel: str = Field(default="", max_length=30)

    @field_validator("ga4", "googleAds", "metaPixel")
    @classmethod
    def validate_identifier(cls, value, info):
        patterns = {
            "ga4": r"G-[A-Z0-9]{4,20}",
            "googleAds": r"AW-[0-9]{5,20}",
            "metaPixel": r"[0-9]{5,25}",
        }
        if value and not re.fullmatch(patterns[info.field_name], value):
            raise ValueError("Invalid tracking identifier")
        return value


Topic = Literal["Property information", "Book a viewing", "Pricing information"]
Source = Literal["website", "project", "sample-campaign"]
Status = Literal["new", "contacted", "closed"]


class Attribution(StrictModel):
    utm_source: str = Field(default="", max_length=80)
    utm_medium: str = Field(default="", max_length=80)
    utm_campaign: str = Field(default="", max_length=80)

    @field_validator("utm_source", "utm_medium", "utm_campaign")
    @classmethod
    def validate_label(cls, value):
        if value and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value):
            raise ValueError("Use short fictional campaign labels")
        return value


class LeadInput(StrictModel):
    projectId: str = Field(default="", max_length=100)
    topic: Topic
    source: Source = "website"
    attribution: Attribution = Field(default_factory=Attribution)


class LeadUpdate(StrictModel):
    status: Status
    note: str = Field(default="", max_length=300)


class Lead(LeadInput, LeadUpdate):
    id: str
    createdAt: int
    projectTitle: str
