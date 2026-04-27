import os
from dotenv import load_dotenv
from openai import OpenAI
load_dotenv()


class OpenAIRouter:
    def __init__(self):
        self.API = os.getenv("LLM_API_KEY")
        self.MODEL = os.getenv("moonshotai/kimi-k2.6")
        self.EMBEDDINGS = os.getenv("text-embedding-3-large")
        self.client = OpenAI(api_key=self.API,  base_url="https://openrouter.ai/api/v1")
    
    def llm_response(self,prompt):
        response = self.client
        r = response.responses.create(
            model = self.MODEL,
            input = prompt,
            temperature=0
        )
        content = r.output_text 
        return content
    
    def Embeddings(self,text):
        response = self.EMBEDDINGS
        response.embeddings.create(
            model = self.EMBEDDINGS,
            input = text
        )
        return [item.embedding for item in response.data]