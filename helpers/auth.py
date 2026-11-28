import os
from pathlib import Path

import requests
from dotenv import load_dotenv

COGNITO_URL = "https://cognito-idp.us-east-1.amazonaws.com"
COGNITO_CLIENT_ID = "65knvqta6p37efc2l3eh26pl5o"


def get_id_token() -> str:
    """Authenticate with Orange Theory's Cognito user pool and return the ID token."""
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")

    username = os.getenv("ORANGE_THEORY_EMAIL")
    password = os.getenv("ORANGE_THEORY_PASSWORD")

    if not username or not password:
        raise ValueError("ORANGE_THEORY_EMAIL and ORANGE_THEORY_PASSWORD must be set in .env file")

    headers = {
        "X-Amz-Target": "AWSCognitoIdentityProviderService.InitiateAuth",
        "X-Otf-Target": "UserAuthentication",
        "Content-Type": "application/x-amz-json-1.1",
    }

    data = {
        "ClientId": COGNITO_CLIENT_ID,
        "AuthFlow": "USER_PASSWORD_AUTH",
        "AuthParameters": {
            "USERNAME": username,
            "PASSWORD": password,
        },
    }

    response = requests.post(
        url=COGNITO_URL,
        headers=headers,
        json=data,
        timeout=30,
    )

    if response.status_code >= 400:
        try:
            message = response.json().get("message", response.text)
        except ValueError:
            message = response.text
        raise RuntimeError(f"Cognito authentication failed ({response.status_code}): {message}")

    id_token = response.json().get("AuthenticationResult", {}).get("IdToken")
    if not id_token:
        raise RuntimeError("Cognito authentication succeeded but returned no IdToken")

    return id_token
