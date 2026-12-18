# Streamlit Guide

Streamlit turns Python scripts into interactive web applications without requiring HTML or JavaScript. It is popular for data dashboards and for chatbot interfaces.

## The rerun execution model

Streamlit executes the whole script from top to bottom every time the user interacts with a widget. Variables are therefore reset on every run, and anything that must survive between runs has to be stored explicitly. This model is simple but has consequences: expensive objects must not be recreated on each interaction.

## Session state

The st.session_state object is a dictionary-like store that persists across reruns for one browser session. It is used to remember the logged-in user, the selected chat and values entered into widgets. A widget that is given a key stores its current value in session state under that key. Streamlit does not allow code to change a widget's value after the widget has been created in the same run, so values must be set before the widget is declared.

## Caching

There are two main caching decorators. The st.cache_data decorator caches the return value of functions that produce serialisable data, such as a loaded DataFrame, and returns a fresh copy each time. The st.cache_resource decorator caches global resources such as database engines, machine learning models and API clients, and returns the same shared object to every session. Loading an embedding model should be wrapped in cache_resource so it is loaded once per server process, not once per message.

## Chat elements

The st.chat_message context manager draws a message bubble for a given role, usually user or assistant. The st.chat_input widget displays a text box pinned to the bottom of the page and returns the submitted string. To show output as it is generated, st.write_stream accepts a generator, renders each piece as it arrives and returns the complete text when it finishes. This makes answers from large language models feel much faster.

## Layout and files

The st.sidebar area is perfect for navigation and settings. Columns, tabs and expanders organise dense interfaces. The st.file_uploader widget returns UploadedFile objects held in memory, which expose the file name and a getvalue method that returns the raw bytes. The default size limit is 200 megabytes per file and can be changed in the server configuration.

## Running the app

Start the application with the command python -m streamlit run followed by the script name. By default the server listens on port 8501. The st.set_page_config call, which sets the title, icon and layout, must be the first Streamlit command executed in the script.
