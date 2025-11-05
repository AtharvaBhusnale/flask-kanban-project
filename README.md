# Python Flask Kanban Project

This is a web-based project management tool built with Flask and tested with Selenium.

## How to Run This Project

1.  **Clone the repository:**
    `git clone <your-repo-url>`

2.  **Create a virtual environment:**
    `python -m venv venv`

3.  **Activate the environment:**
    `.\venv\Scripts\activate`

4.  **Install dependencies:**
    `pip install -r requirements.txt`

5.  **Run the application:**
    `python app.py`
    (The app will be at http://127.0.0.1:5000)

## How to Run the Tests

1.  Stop the server (`Ctrl+C`).
2.  Make sure the server is **NOT** running.
3.  Manually delete the `projects.db` file.
4.  Run the server in one terminal: `python app.py`
5.  In a **second terminal**, run pytest: `pytest --html=report.html`
