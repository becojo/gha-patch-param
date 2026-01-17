from ..config import Config, ConfigAction, ConfigActionValue

actions = [
    # keep-sorted start block=yes
    ConfigAction(
        name="StyraInc/setup-regal",
        param="version",
        value=ConfigActionValue(
            github_release="open-policy-agent/regal",
            strip_prefix="v",
        ),
    ),
    ConfigAction(
        name="astral-sh/setup-uv",
        param="version",
        value=ConfigActionValue(
            github_release="astral-sh/uv",
        ),
    ),
    ConfigAction(
        name="azure/setup-helm",
        param="version",
        value=ConfigActionValue(
            github_release="helm/helm",
        ),
    ),
    ConfigAction(
        name="golangci/golangci-lint-action",
        param="version",
        value=ConfigActionValue(
            github_release="golangci/golangci-lint",
        ),
    ),
    ConfigAction(
        name="hashicorp/setup-terraform",
        param="terraform_version",
        value=ConfigActionValue(
            github_release="hashicorp/terraform",
            strip_prefix="v",
        ),
    ),
    ConfigAction(
        name="ko-build/setup-ko",
        param="version",
        value=ConfigActionValue(
            github_release="ko-build/ko",
        ),
    ),
    ConfigAction(
        name="open-policy-agent/setup-opa",
        param="version",
        value=ConfigActionValue(
            github_release="open-policy-agent/opa",
            strip_prefix="v",
        ),
    ),
    ConfigAction(
        name="oven-sh/setup-bun",
        param="bun-version",
        value=ConfigActionValue(
            github_release="oven-sh/bun",
            strip_prefix="bun-v",
        ),
    ),
    ConfigAction(
        name="sigstore/cosign-installer",
        param="cosign-release",
        value=ConfigActionValue(
            github_release="sigstore/cosign",
        ),
    ),
    # keep-sorted end
]

config = Config(actions=actions)
