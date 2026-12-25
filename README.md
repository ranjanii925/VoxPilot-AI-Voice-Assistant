# VoxPilot – AI Voice Assistant 

VoxPilot is a personal voice assistant built using Python. I developed this project to make everyday tasks easier through voice commands.

Instead of typing everything, users can speak to the assistant. It converts speech into text, understands what the user wants and performs the requested action.

## What can VoxPilot do?

- **Voice Commands:** Give commands using your microphone.
- **Speech to Text:** Converts voice into text using Faster-Whisper.
- **AI Assistant:** Uses Ollama (Llama 3.2) to understand user requests.
- **Reminders:** Add, edit, delete and manage reminders.
- **Web Search:** Search for information online.
- **Text Summarization:** Get short summaries of long text.
- **Question Answering:** Ask questions and get AI-generated responses.

## Tools and Technologies

- Python
- Streamlit
- Faster-Whisper
- Ollama – Llama 3.2
- SQLite
- DuckDuckGo Search

## How It Works

1. The user gives a command through the microphone.
2. Faster-Whisper converts the voice into text.
3. The AI model understands the command.
4. Based on the request, the assistant performs the action.
5. The result is displayed on the screen.

## Getting Started

### Clone the Repository

```bash
git clone https://github.com/ranjanii925/VoxPilot-AI-Voice-Assistant.git
```

### Open the Project Folder

```bash
cd VoxPilot-AI-Voice-Assistant
```

### Create a Virtual Environment

```bash
python -m venv voice_env
```

### Activate the Environment

For Windows:

```bash
voice_env\Scripts\activate
```

### Install the Required Packages

```bash
pip install -r requirements.txt
```

### Set Up Ollama

Download Ollama from https://ollama.com/

Then download the Llama 3.2 model:

```bash
ollama pull llama3.2
```

Make sure Ollama is running before starting the project.

### Run the Application

```bash
streamlit run app.py
```

## Example Commands

- Remind me to prepare for my interview tomorrow.
- Search for Python interview questions.
- Summarize this text.
- Explain machine learning.
- Show my reminders.

## My Experience

Building VoxPilot helped me understand how different technologies can work together in a real-world application. I got hands-on experience with Python, speech recognition, LLM integration, SQLite and Streamlit.

I also learned how to convert user commands into actions instead of just generating text responses.

## Future Improvements

- Add more voice-based actions.
- Improve AI response accuracy.
- Add more automation features.
- Improve the application interface.
- Make the application accessible online.

---

**Developed by Ranjani S**

B.E. Electronics and Communication Engineering
