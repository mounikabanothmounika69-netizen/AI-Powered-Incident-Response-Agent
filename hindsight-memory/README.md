
# Hindsight Incident Memory Module

## Project
AI-Powered Incident Response Agent

## Member Responsibility
Persistent memory and learning using Hindsight Cloud.

## Features

1. Store historical incident information.
2. Retrieve similar past incidents.
3. Store engineer-confirmed feedback.
4. Identify recurring incident patterns using reflection.
5. Provide historical context to the AI incident analyzer.

## Technologies
- Python
- Hindsight Cloud
- Hindsight Python SDK
- python-dotenv

## Project Files

- hindsight_connection.py – Hindsight Cloud connection
- store_memory.py – Store incident memories
- retrieve_memory.py – Retrieve similar incidents
- feedback_memory.py – Store engineer feedback
- reflect_memory.py – Analyze recurring patterns
- memory_service.py – Interface for other team members
- main.py – Testing and execution

## Setup

1. Create a Python virtual environment.
2. Install dependencies:

   pip install hindsight-client python-dotenv

3. Create a .env file with:

   HINDSIGHT_API_URL=YOUR_API_URL
   HINDSIGHT_API_KEY=YOUR_API_KEY
   HINDSIGHT_BANK_ID=incident-team

4. Run:

   python main.py

## Integration

Member 3 can use memory_service.py to retrieve historical incident context and store confirmed incident outcomes.

## Important

Never commit API keys or the .env file to GitHub.
