# SafeSpace: Smart Campus Safety and Incident Management System

A web app for reporting and tracking campus safety incidents, built with Python and Streamlit, using MongoDB Atlas and Redis Cloud. Made as a NoSQL Database course project at VIT.

## Features
- Dashboard with incident counts by status and the five most recent incidents
- Report, view, update and delete incidents (deletion needs confirmation)
- Incident status cached in Redis for one hour
- Separate Redis key-value demonstration page

## Tech stack
Python, Streamlit, MongoDB Atlas (PyMongo), Redis Cloud (redis-py), python-dotenv

## How the two databases are used
- **MongoDB** is the permanent store for full incident documents (`SafeSpaceDB.incidents`).
- **Redis** holds temporary status values under `safespace:incident:<incident_id>:status`.

## Setup
1. Clone the repository and open the folder.
2. Create and activate a virtual environment (Windows PowerShell):
   ```
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and fill in your own MongoDB and Redis details.
5. Allow your IP address in MongoDB Atlas Network Access.
6. Test the connections: `python test_mongodb.py` and `python test_redis.py`
7. Run the app: `streamlit run app.py`

## Limitations and future work
This is a classroom demonstration without user authentication or role-based access. Planned ideas include login, search and filters, image attachments and notifications.

## Author
Alina Fathima
