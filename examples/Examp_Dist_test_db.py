
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from typing import TypedDict

load_dotenv()

# Define the expected output structure
class Review(TypedDict):
    summary: str
    sentiment: str
    pros: list[str]
    cons: list[str]
    rating: int

# Initialize Groq model
model = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)

# Enable structured output
structured_model = model.with_structured_output(
    Review,
    method="json_schema",
    strict=True
)

# Sample review
result = structured_model.invoke("""
The hardware is great, but the software feels bloated.
There are too many pre-installed apps that I cannot remove.
The UI looks outdated compared to other brands.
""")

print(result)

print("\nSummary:", result["summary"])
print("Sentiment:", result["sentiment"])
print("Pros:", result["pros"])
print("Cons:", result["cons"])
print("Rating:", result["rating"])
