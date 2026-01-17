from pydantic import BaseModel, Field


class ConfigActionValue(BaseModel):
    strip_prefix: str | None = None
    string: str | None = None
    github_release: str | None = None


class ConfigAction(BaseModel):
    name: str
    param: str
    value: ConfigActionValue



class Config(BaseModel):
    actions: list[ConfigAction] = Field(default_factory=list)


