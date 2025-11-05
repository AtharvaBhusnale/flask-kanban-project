import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os

BASE_URL = "http://127.0.0.1:5000"


@pytest.fixture
def driver():
    # NOTE: The database must be deleted manually
    # BEFORE starting the server for a clean test.

    driver = webdriver.Chrome()
    driver.get(BASE_URL)
    yield driver
    # Teardown
    driver.quit()


# --- Helper Function for DRY tests ---
def register_and_login(driver, username, password):
    """Helper to register and login a user."""
    driver.get(BASE_URL + "/register")
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.NAME, "username"))
    )
    driver.find_element(By.NAME, "username").send_keys(username)
    driver.find_element(By.NAME, "password").send_keys(password)
    driver.find_element(By.TAG_NAME, "form").submit()

    # Wait for login page to load after registration
    WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.TAG_NAME, "h2")))

    # Login
    driver.get(BASE_URL + "/login")
    driver.find_element(By.NAME, "username").send_keys(username)
    driver.find_element(By.NAME, "password").send_keys(password)
    driver.find_element(By.TAG_NAME, "form").submit()

    # Wait for dashboard to load
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.TAG_NAME, "h2"), "Welcome")
    )


# --- Test Cases ---


def test_login_required(driver):
    """Tests that accessing the dashboard redirects to login."""
    driver.get(BASE_URL + "/")
    WebDriverWait(driver, 5).until(EC.url_contains("/login"))
    assert "login" in driver.current_url
    assert "Login" in driver.find_element(By.TAG_NAME, "h2").text


def test_register_and_login(driver):
    """Tests user registration and successful login."""
    register_and_login(driver, "testuser1", "pass123")
    # This assertion is the only one we need, as the helper handles the login wait
    assert "Welcome, testuser1!" in driver.find_element(By.TAG_NAME, "h2").text


def test_create_project_and_task(driver):
    """Tests creating a project, then adding a task to it."""
    register_and_login(driver, "testuser2", "pass123")

    # Create project
    driver.find_element(By.NAME, "project_name").send_keys("My Test Project")
    driver.find_element(By.CSS_SELECTOR, "form[action='/project/new']").submit()

    # Wait for project to appear and click it
    project_link = WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.LINK_TEXT, "My Test Project"))
    )
    project_link.click()

    # We should be on the project view page
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.TAG_NAME, "h1"), "My Test Project")
    )
    assert "Kanban Board: My Test Project" in driver.page_source

    # Add a task
    driver.find_element(By.NAME, "task_content").send_keys("My First Task")
    driver.find_element(By.CSS_SELECTOR, "form[action*='/add_task']").submit()

    # Wait for task to appear in the "To Do" column
    todo_col = driver.find_element(By.ID, "todo-col")
    task = WebDriverWait(todo_col, 5).until(
        EC.presence_of_element_located((By.TAG_NAME, "p"))
    )
    assert "My First Task" in task.text


def test_move_task_status(driver):
    """The most complex test: creates a task and moves it across the board."""
    register_and_login(driver, "testuser3", "pass123")

    # --- Setup: Create Project and Task ---
    driver.find_element(By.NAME, "project_name").send_keys("Move Task Project")
    driver.find_element(By.CSS_SELECTOR, "form[action='/project/new']").submit()
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.LINK_TEXT, "Move Task Project"))
    ).click()
    driver.find_element(By.NAME, "task_content").send_keys("Task to be moved")
    driver.find_element(By.CSS_SELECTOR, "form[action*='/add_task']").submit()

    # Wait for task to appear in "To Do"
    task_text = "Task to be moved"
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located(
            (By.XPATH, f"//div[@id='todo-col']//p[contains(text(), '{task_text}')]")
        )
    )

    # --- 1. Move from 'To Do' to 'In Progress' ---
    move_to_progress_link = driver.find_element(
        By.XPATH,
        f"//p[contains(text(), '{task_text}')]/following-sibling::div/a[contains(text(), 'Start')]",
    )
    move_to_progress_link.click()

    # Wait for the task to appear in the "In Progress" column
    inprogress_task = WebDriverWait(driver, 5).until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                f"//div[@id='inprogress-col']//p[contains(text(), '{task_text}')]",
            )
        )
    )
    assert inprogress_task is not None

    # --- 2. Move from 'In Progress' to 'Done' ---
    move_to_done_link = driver.find_element(
        By.XPATH,
        f"//p[contains(text(), '{task_text}')]/following-sibling::div/a[contains(text(), 'Finish')]",
    )
    move_to_done_link.click()

    # Wait for the task to appear in the "Done" column
    done_task = WebDriverWait(driver, 5).until(
        EC.presence_of_element_located(
            (By.XPATH, f"//div[@id='done-col']//p[contains(text(), '{task_text}')]")
        )
    )
    assert done_task is not None


# -----------------------------------------------------------------
# --- FAILING TEST CASES (FOR DEMONSTRATION) ---
# -----------------------------------------------------------------


def test_invalid_login(driver):
    """
    This test will FAIL.
    It registers a user and then tries to log in with a WRONG password.
    It incorrectly asserts that the login was successful.
    """
    # Register a user first
    register_and_login(driver, "fail_user1", "correct_password")
    driver.get(BASE_URL + "/logout")  # Log out

    # Try to log in with the wrong password
    driver.get(BASE_URL + "/login")
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.NAME, "username"))
    )
    driver.find_element(By.NAME, "username").send_keys("fail_user1")
    driver.find_element(By.NAME, "password").send_keys("WRONG_PASSWORD")
    driver.find_element(By.TAG_NAME, "form").submit()

    # The app will show an error and stay on the login page.
    # This assertion expects the dashboard, so it will fail.
    assert "dashboard" in driver.current_url


def test_add_empty_task(driver):
    """
    This test will FAIL.
    It logs in, creates a project, and tries to add an EMPTY task.
    The app correctly prevents this, but the test asserts that the task was added.
    """
    register_and_login(driver, "fail_user2", "pass123")

    # Create project
    driver.find_element(By.NAME, "project_name").send_keys("Empty Task Project")
    driver.find_element(By.CSS_SELECTOR, "form[action='/project/new']").submit()

    # Wait for project and click it
    project_link = WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.LINK_TEXT, "Empty Task Project"))
    )
    project_link.click()

    # Wait for project page to load
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.TAG_NAME, "h1"), "Empty Task Project")
    )

    # Try to add an empty task
    driver.find_element(By.NAME, "task_content").send_keys("")  # Send empty string
    driver.find_element(By.CSS_SELECTOR, "form[action*='/add_task']").submit()

    # The app will *not* add the task.
    # This test will wait 5 seconds looking for a task and then time out,
    # or assert False if we check the count. Let's check for any task.
    todo_col = driver.find_element(By.ID, "todo-col")

    # This assertion will fail because no task is added.
    tasks_in_col = todo_col.find_elements(By.TAG_NAME, "p")
    assert len(tasks_in_col) > 0, "No task was found, but the test expected one."
