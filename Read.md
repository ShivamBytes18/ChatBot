# Multi-User GenAI Chatbot

A multi-user AI chatbot built with **Streamlit, LangChain, Groq, MySQL, and ChromaDB**. It provides an interactive conversational experience with user authentication, multiple chat sessions, persistent conversation history, and semantic memory.

The project combines a relational database for structured user and chat data with a vector database for retrieving relevant conversational context.

## Features

- **AI-powered conversations:** Generate responses using Groq-hosted LLMs through LangChain.
- **User authentication:** Sign up and log in using email and password.
- **Password security:** Hash passwords using bcrypt instead of storing plain-text passwords.
- **Multiple chat sessions:** Create, switch between, rename, and delete conversations.
- **Persistent chat history:** Store users, chat sessions, and messages in MySQL.
- **Semantic memory:** Use ChromaDB and embeddings to retrieve relevant previous conversation context.
- **User-isolated memory:** Filter semantic memory using user and session metadata.
- **Interactive interface:** Chat interface and session management using Streamlit.

## Tech Stack

| Category | Technologies |
|---|---|
| Language | Python |
| Frontend | Streamlit |
| LLM | Groq API |
| LLM Framework | LangChain |
| Embeddings | FastEmbed |
| Embedding Model | BAAI/bge-small-en-v1.5 |
| Vector Database | ChromaDB |
| Relational Database | MySQL |
| ORM | SQLAlchemy |
| Authentication | bcrypt |
| Configuration | python-dotenv |

## Architecture

```text
                  User
                   |
                   v
             Streamlit UI
                   |
             Authentication
                   |
             bcrypt + MySQL
                   |
             Chat Management
                   |
          +--------+---------+
          |                  |
          v                  v
     MySQL Database      ChromaDB
          |                  |
    Chat Sessions       Semantic Search
    Messages            Relevant Memories
          |                  |
          +--------+---------+
                   |
                   v
             LangChain
                   |
                   v
                Groq LLM
                   |
                   v
             AI Response
                   |
                   v
             Streamlit UI
```

## Project Structure

```text
genai-chatbot/
│
├── chatbot.py             # Main Streamlit application
├── auth.py                # Signup, login and logout
├── database.py            # MySQL connection and configuration
├── models.py              # SQLAlchemy database models
├── init_database.py       # Database table initialization
│
├── chroma_db/             # Persistent vector database
├── .env                   # API keys and database credentials
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd genai-chatbot
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure MySQL

Install MySQL Server and MySQL Workbench.

Create the database:

```sql
CREATE DATABASE ai_chatbot;
```

Configure your database credentials in the `.env` file.

The application uses SQLAlchemy to initialize the required tables.

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key

DB_HOST=localhost
DB_PORT=3306
DB_NAME=ai_chatbot
DB_USER=chatbot_user
DB_PASSWORD=your_mysql_password
```

Never upload your `.env` file or expose your API keys publicly.

### 6. Initialize the database

```bash
python init_database.py
```

### 7. Run the application

```bash
python -m streamlit run chatbot.py
```

Open the local URL displayed in your terminal.

## Database Design

The project uses three relational tables:

| Table | Purpose |
|---|---|
| `users` | Stores user account information |
| `chat_sessions` | Stores conversations associated with users |
| `messages` | Stores user and assistant messages |

ChromaDB stores vector representations of conversational exchanges along with metadata used to retrieve relevant memories.

## How It Works

1. A user creates an account or logs in.
2. The application identifies the authenticated user.
3. The user creates a new chat or selects an existing session.
4. The question is processed by the application.
5. ChromaDB retrieves relevant semantic memories using user and session filters.
6. LangChain combines the retrieved context with recent chat history.
7. Groq generates the response.
8. The conversation is saved in MySQL and its semantic memory is stored in ChromaDB.

## Future Improvements

- Streaming AI responses.
- Conversation export to PDF or Markdown.
- File uploads and document-based RAG.
- Long-term memory across multiple chat sessions.
- Conversation summarization for better context management.
- Admin dashboard and usage analytics.
- Rate limiting and stronger production authentication.
- Deployment with a cloud-hosted database and vector storage.

## Learning Outcomes

Through this project, I am exploring:

- Integrating LLM APIs into Python applications.
- Building conversational applications using LangChain.
- Understanding embeddings and semantic similarity search.
- Using vector databases for conversational memory.
- Designing relational database schemas using MySQL.
- Implementing password hashing and authentication.
- Managing persistent chat history and multiple user sessions.

## Author

**Shivam Upadhyay**

- GitHub: https://github.com/ShivamBytes18
- LinkedIn: https://www.linkedin.com/in/shivam-upadhyay-0811182aa