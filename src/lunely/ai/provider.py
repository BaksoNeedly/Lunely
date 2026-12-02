from typing import Protocol


class AIProvider(Protocol):
    
    def generate_prompt(self, prompt: str) -> str:
        ...
        
    def get_ai(self) -> object:
        ...