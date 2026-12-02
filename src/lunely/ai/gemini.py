from google import genai

from lunely.ai.provider import AIProvider


class GeminiAI(AIProvider):
    
    def __init__(
        self,
        api: str,
        model: str
    ) -> None:
        self._client = genai.Client(api_key=api)
        self._model = model
        
    def get_ai(self) -> genai.Client:
        return self._client
    
    def generate_prompt(self, prompt: str) -> str:
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt
        )
        return response.text or ""
