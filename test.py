# from langchain_ollama import OllamaLLM
import json, re
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("LLM_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")


client = OpenAI(
    api_key=API_KEY,
    base_url="https://openrouter.ai/api/v1"
)
# llm = OllamaLLM(model="llama3.2:3b", temperature=0.0)

roles = ["ai enginner"]

def get_skills(role):

    prompt = f"""
    #role
    you are a expert industry skill extraction using the role.
    #task
    you are task is to extract technical skills related to role
    #follow the rules
    1. dont add other role skills
    2. avoid hallucination
    3. extract every skills related to the role 
    4. include only real word industry skills.
    5. must cover all categories
    6. Avoid duplicates and generic words like "Technology", "IT skills".
    7. Only include skills actually used in industry job roles.
    8. If role is AI Engineer → MUST include LLM or GenAI-related skills.
    #input
    {role}
    # OUTPUT
    Return ONLY JSON array
"""

    # response = llm.invoke(prompt)

    # cleaned = response.strip().replace("```json", "").replace("```", "")
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a senior ATS skill extraction engine."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2
    )

    content = response.choices[0].message.content
    cleaned = content.strip()
    try:
        return json.loads(cleaned)
    except:
        match = re.search(r'\[(.*?)\]', cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                return re.findall(r'"([^"]+)"', match.group(1))

    return []

# ✅ RUN FOR EACH ROLE
result = {}

for role in roles:
    result[role] = get_skills(role)

print(result)