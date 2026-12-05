# DRISHTI – AI Voice Receptionist & Ordering Assistant

DRISHTI is a multilingual AI-powered voice receptionist and ordering assistant designed for small businesses such as restaurants.

It allows customers to interact naturally with an AI assistant, ask questions about the business, explore the menu, and place orders using text or voice.

## Features

- AI-powered conversations using Groq
- Multilingual text and voice interaction
- Voice input and speech responses
- Restaurant information retrieval using Olostep
- Menu and price queries
- Automatic order calculation
- AI-guided order placement and confirmation
- Order cancellation
- SQLite database for storing orders
- Business dashboard with order and revenue statistics
- Order history page

## Technologies Used

- Python
- Flask
- Groq API
- Olostep API
- SQLite
- HTML, CSS and JavaScript
- Web Speech API

## Project Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Drishti
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure API keys

Create a `.env` file in the project folder and add:

```env
GROQ_API_KEY=your_groq_api_key
OLOSTEP_API_KEY=your_olostep_api_key
```

Replace the placeholders with your own API keys.

### 6. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Project Structure

```text
Drishti/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
│
├── templates/
│   ├── index.html
│   ├── dashboard.html
│   └── order_history.html
│
├── static/
│   ├── style.css
│   └── script.js
│
└── database/
```

## Demo

Demo Video: Coming soon

Pitch Deck: Coming soon

Live Demo: Coming soon

## Note

- API keys are required to use the AI features.
- Never upload your actual `.env` file or API keys to GitHub.
- Voice features work best in a supported browser such as Microsoft Edge.

## Author

Developed as an AI-powered solution for small-business customer interaction and order management.