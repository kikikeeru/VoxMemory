
# VoxMemory – Your Voice-Powered Second Brain

VoxMemory is a simple personal memory management application that helps users save, organize, and retrieve important information using a voice-friendly interface.

## Features

- Save personal notes and memories.
- Organize memories into categories.
- Edit and delete saved memories.
- Create, complete, and delete reminders.
- Voice input using browser speech recognition.
- Ask VoxMemory to find saved information using keyword matching.
- Export memories as CSV.
- Download and restore JSON backups.
- Dashboard to view memory and reminder statistics.
- Multiple language options in the interface.

## Technology Stack

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask
- **Database:** SQLite
- **Voice Input:** Browser Speech Recognition API
- **Deployment:** Docker

## Project Structure

```text
VoxMemory/
├── app.py
├── Dockerfile
├── requirements.txt
├── .dockerignore
├── README.md
└── templates/
    └── index.html
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd VoxMemory
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the application

```bash
python app.py
```

### 4. Open in browser

Visit:

http://127.0.0.1:5000

## Docker Setup

Build the Docker image:

```bash
docker build -t voxmemory .
```

Run the container:

```bash
docker run -p 5000:5000 voxmemory
```

Open http://localhost:5000 in your browser.

## Database

VoxMemory uses SQLite to store memories and reminders locally.

## Future Enhancements

- Improved AI-powered semantic search.
- More language support.
- Reliable scheduled notifications.
- Cloud synchronization.

## Project Purpose

VoxMemory aims to make everyday information management easier by providing a simple, voice-friendly digital memory assistant.

---

**Built for the Scaler Wispr Hackathon 2026.**
