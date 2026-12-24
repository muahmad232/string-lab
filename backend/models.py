"""Validated public API contracts and intentionally bounded demo workloads."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Algorithm = Literal["naive", "rabin_karp", "kmp"]
Family = Literal[
    "natural_english", "random_sigma2", "random_sigma4", "random_sigma26",
    "adverse_unary", "repeated_prefix",
]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DatasetRequest(Model):
    family: Family = "random_sigma4"
    n: int = Field(default=25_000, ge=1, le=1_000_000)
    m: int = Field(default=20, ge=1, le=2_000)
    outcome: Literal["successful", "unsuccessful"] = "successful"
    seed: int = Field(default=251, ge=0, le=2**32 - 1)

    @model_validator(mode="after")
    def valid_lengths(self):
        if self.m > self.n:
            raise ValueError("Generated pattern length m must not exceed text length n.")
        return self


class SearchRequest(Model):
    text: str | None = Field(default=None, max_length=1_000_000)
    pattern: str | None = Field(default=None, min_length=1, max_length=2_000)
    dataset: DatasetRequest | None = None
    repeats: int = Field(default=3, ge=1, le=7)
    modulus: int = Field(default=1_000_000_007, ge=2, le=2_147_483_647)
    measure_memory: bool = False

    @model_validator(mode="after")
    def valid_source(self):
        if self.dataset is not None:
            if self.text is not None or self.pattern is not None:
                raise ValueError("Provide either a generated dataset or custom text and pattern, not both.")
        elif self.text is None or self.pattern is None:
            raise ValueError("Custom searches require both text and a non-empty pattern.")
        if self.text is not None and (not self.text.isascii() or not self.pattern.isascii()):
            raise ValueError("This project models ASCII text. Use ASCII characters for the live demo.")
        return self


class RunRequest(SearchRequest):
    algorithm: Algorithm = "kmp"


class CompareRequest(SearchRequest):
    algorithms: list[Algorithm] = Field(default_factory=lambda: ["naive", "rabin_karp", "kmp"], min_length=1, max_length=3)

    @model_validator(mode="after")
    def distinct_algorithms(self):
        if len(self.algorithms) != len(set(self.algorithms)):
            raise ValueError("Choose each algorithm at most once.")
        return self


class TraceRequest(Model):
    algorithm: Algorithm = "kmp"
    text: str = Field(default="ababcabcabababd", max_length=160)
    pattern: str = Field(default="ababd", min_length=1, max_length=32)
    modulus: int = Field(default=13, ge=2, le=2_147_483_647)


class LogRequest(Model):
    algorithms: list[Algorithm] = Field(default_factory=lambda: ["kmp"], min_length=1, max_length=3)
    signature: str = Field(default="ERROR 503", min_length=1, max_length=100)
    repeats: int = Field(default=1, ge=1, le=3)

    @model_validator(mode="after")
    def distinct_algorithms(self):
        if len(self.algorithms) != len(set(self.algorithms)):
            raise ValueError("Choose each algorithm at most once.")
        return self
