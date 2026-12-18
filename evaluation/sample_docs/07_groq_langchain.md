# Groq and LangChain

Groq provides very fast hosted inference for open-weight language models. Its hardware is a custom chip called the Language Processing Unit, or LPU, designed for sequential token generation. Responses often stream at hundreds of tokens per second, which suits interactive chat.

## API access

Access requires an API key created in the Groq console. By convention the key is stored in an environment variable named GROQ_API_KEY, and the langchain-groq integration reads it automatically. Keys should live in a .env file that is excluded from version control, never in source code. Groq enforces rate limits expressed in requests per minute and tokens per minute, and the free tier has tighter limits than paid plans. When a limit is exceeded the API returns an HTTP 429 error, and clients should wait and retry with exponential backoff.

## The ChatGroq class

LangChain wraps the API in the ChatGroq chat model. Important constructor arguments are model, which selects the model such as openai/gpt-oss-20b, temperature, which controls randomness, and max_tokens, which caps the answer length. A temperature near 0 gives deterministic, factual answers, whereas values around 0.7 give more varied and creative text. The invoke method returns a full message, stream yields chunks as they are generated, and ainvoke provides an asynchronous version.

## LangChain Expression Language

LangChain Expression Language, known as LCEL, composes components with the pipe operator. A common chain is a prompt template piped into a model piped into an output parser. Each component implements the Runnable interface, so every chain automatically supports invoke, stream and batch. The ChatPromptTemplate class builds a list of messages from templates, and MessagesPlaceholder inserts a variable-length conversation history. StrOutputParser converts the model's message into a plain string.

## Structured output

The with_structured_output method asks the model to reply with data that matches a schema, such as a Pydantic class or a TypedDict. This is useful when the application needs reliable fields instead of free text, for example extracting a list of facts. Not every model supports strict JSON schema enforcement, so a fallback that parses a JSON array from plain text is a pragmatic alternative.

## Prompt design for memory

When injecting memory into a prompt, label each section clearly, for instance user profile, document context and past conversations, and tell the model how each should be used. Keep recent messages as real chat turns rather than flattening them into one string, because the model follows role structure better.
