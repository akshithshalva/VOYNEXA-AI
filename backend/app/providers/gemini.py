import httpx
import time


class GeminiProvider:
    def __init__(self, api_key: str, model: str, timeout_seconds: float):
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate_json(self, system_instruction: str, prompt: str, temperature: float = 0.3) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": temperature,
            },
        }
        timeout = httpx.Timeout(
            max(self.timeout_seconds, 60.0),
            connect=min(self.timeout_seconds, 10.0),
        )
        with httpx.Client(timeout=timeout) as client:
            for attempt in range(3):
                response = client.post(
                    url,
                    headers={"x-goog-api-key": self.api_key},
                    json=payload,
                )
                if response.status_code != 503 or attempt == 2:
                    break
                time.sleep(0.5 * (2 ** attempt))
        if response.status_code >= 400:
            try:
                body = response.json()
            except ValueError:
                body = {}
            error = body.get("error", {}) if isinstance(body, dict) else {}
            message = error.get("message") if isinstance(error, dict) else None
            if message:
                raise RuntimeError(f"Gemini API returned HTTP {response.status_code}: {message}")
            response.raise_for_status()
        candidates = response.json().get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = "".join(part.get("text", "") for part in parts)
        if not text:
            raise ValueError("Gemini returned no generated text.")
        return text
