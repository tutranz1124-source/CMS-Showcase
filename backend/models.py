"""Server-side project contract; matches the existing demo's field names."""
import re
import unicodedata
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFD", value).replace("đ", "d").replace("Đ", "d")
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:80].rstrip("-") or "project"


MediaKey = Annotated[str, StringConstraints(pattern=r"^(hero|canopy|meridian|studio|interior|upload-[0-9a-f]{32})$")]
CoverKey = Annotated[str, StringConstraints(pattern=r"^(auto|hero|canopy|meridian|studio|interior|upload-[0-9a-f]{32})$")]


class ProjectInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    title: str = Field(min_length=1, max_length=80)
    location: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=500)
    status: Literal["draft", "published"] = "draft"
    slug: str = Field(default="", max_length=80)
    landingUrl: str = Field(default="", max_length=2048)
    seoTitle: str = Field(default="", max_length=70)
    seoDescription: str = Field(default="", max_length=160)
    coverImage: CoverKey = "auto"
    coverAlt: str = Field(default="", max_length=160)
    propertyType: Literal["", "Residential", "Mixed-use", "Commercial", "Other"] = ""
    developmentStage: Literal["", "Concept", "Planned", "Under construction", "Completed"] = ""
    extendedDescription: str = Field(default="", max_length=2000)
    highlights: list[Annotated[str, StringConstraints(min_length=1, max_length=100)]] = Field(default_factory=list, max_length=5)
    gallery: list[MediaKey] = Field(default_factory=list, max_length=3)

    @field_validator("gallery")
    @classmethod
    def unique_gallery(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Choose distinct gallery images")
        return value

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        if value and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
            raise ValueError("Use lowercase letters, digits and single hyphens")
        return value

    @field_validator("landingUrl")
    @classmethod
    def validate_landing_url(cls, value: str) -> str:
        if not value or value == "./landing-demo.html":
            return value
        if not value.lower().startswith("https://") or any(c.isspace() or c == "\\" or ord(c) < 32 or ord(c) == 127 for c in value):
            raise ValueError("Use an HTTPS URL")
        try:
            parsed = urlsplit(value)
            if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or "%" in parsed.netloc or parsed.port == 0
                or not re.fullmatch(r"[A-Za-z0-9.-]+|[0-9A-Fa-f:.]+", parsed.hostname)):
                raise ValueError
        except ValueError:
            raise ValueError("Invalid HTTPS landing URL") from None
        return value


class Project(ProjectInput):
    id: str
