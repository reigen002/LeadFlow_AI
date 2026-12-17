"""Create a local operator credential, then apply migrations."""

import secrets
from app.config import ROOT
from app.db import Database
from dotenv import dotenv_values


def main():
    env = ROOT / ".env"
    if not env.exists():
        sample = (ROOT / ".env.example").read_text()
        with env.open("x", encoding="utf-8") as stream:
            stream.write(
                sample.replace(
                    "OPERATOR_TOKEN=\n",
                    "OPERATOR_TOKEN=" + secrets.token_urlsafe(32) + "\n",
                )
            )
    from app.config import Settings

    Database(Settings().url).migrate()
    print(
        "CRM migrated. Use OPERATOR_TOKEN from your local .env to unlock the console."
    )
    if not dotenv_values(env).get("OPERATOR_TOKEN"):
        print(
            "Your existing .env has an empty OPERATOR_TOKEN. Set a private token before starting the console."
        )


if __name__ == "__main__":
    main()
