from dataclasses import dataclass, field
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    url: str = os.getenv("DATABASE_URL", "sqlite:///data/leadflow.db")
    provider: str = os.getenv("PROVIDER", "mock")
    prompt: str = os.getenv("PROMPT_VERSION", "v2")
    model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini-2024-07-18")
    key: str = field(default=os.getenv("OPENAI_API_KEY", ""), repr=False)
    token: str = field(default=os.getenv("OPERATOR_TOKEN", ""), repr=False)
    cap: int = int(os.getenv("MESSAGE_CAP", "5"))
    clarify: int = int(os.getenv("CLARIFY_SECONDS", "86400"))
    followup: int = int(os.getenv("FOLLOWUP_SECONDS", "60"))
    hot: int = int(os.getenv("HOT_THRESHOLD", "72"))
    warm: int = int(os.getenv("WARM_THRESHOLD", "38"))
    days: int = int(os.getenv("CALENDAR_DAYS", "3"))
    local_url: str = os.getenv("LOCAL_LLM_URL", "http://127.0.0.1:8091/v1")
    local_model: str = os.getenv("LOCAL_MODEL_ID", "leadflow-local")
    local_label: str = os.getenv(
        "LOCAL_MODEL_LABEL", os.getenv("LOCAL_MODEL_ID", "leadflow-local")
    )

    def __post_init__(self):
        if self.provider not in {"mock", "openai", "local"} or self.prompt not in {
            "v1",
            "v2",
        }:
            raise ValueError("Unknown provider or prompt")
        if (
            not 0 < self.warm < self.hot <= 100
            or min(self.cap, self.followup) < 0
            or min(self.days, self.clarify) < 1
        ):
            raise ValueError("Invalid thresholds or schedule")
        if self.provider == "openai" and not self.key:
            raise ValueError("Set OPENAI_API_KEY before selecting OpenAI")
