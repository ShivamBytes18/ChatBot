# MySQL and SQLAlchemy for Application Data

MySQL is a widely used open-source relational database. In a chatbot, it is the right place for structured data that needs transactions and constraints: user accounts, chat sessions and message history. Vector databases complement it but do not replace it.

## Connecting with SQLAlchemy

SQLAlchemy is the standard Python toolkit for working with relational databases. The create_engine function builds an Engine that manages a pool of connections. With the PyMySQL driver, the connection URL starts with mysql+pymysql. Setting pool_pre_ping to true makes the pool test a connection before using it, which prevents errors caused by connections that the server closed after being idle. The pool_recycle option discards connections older than a given number of seconds, commonly 1800.

## Sessions and transactions

A Session represents a unit of work. Objects are added to the session, and nothing is written until commit is called. If an exception occurs, rollback restores the previous state. The recommended pattern is to open a session, perform work inside a try block, roll back on error and always close the session in a finally block. Streamlit apps should create a short-lived session for each operation rather than sharing one global session between threads.

## Schema design

Each table should have a primary key. This project uses 36-character UUID strings so identifiers cannot be guessed. Foreign keys such as user_id on chat_sessions enforce referential integrity. A composite index on session_id and created_at makes it fast to load the latest messages of a conversation. A unique index on the email column prevents duplicate accounts.

## Character sets and timestamps

Use the utf8mb4 character set so that emoji and all languages are stored correctly; the older utf8 alias in MySQL only supports three bytes per character. A plain DATETIME column stores whole seconds, so two rows inserted within the same second have identical timestamps. When ordering by time, add a tie-breaker such as the role or an auto-increment column to keep the order deterministic.

## Schema creation and migrations

Base.metadata.create_all creates tables that do not yet exist, but it never alters existing tables. When columns change in a production system, use a migration tool such as Alembic, which records each schema change as a versioned script that can be applied or reverted.

## Security

Never build SQL by concatenating user input. The ORM and bound parameters protect against SQL injection. Store the database password in environment variables, create a dedicated MySQL user with only the privileges the application needs, and never commit the .env file to version control.
