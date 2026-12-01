"""Verifies that after adding three todos and completing one, the Active filter shows the two remaining active todos."""
import os
from playwright.sync_api import Page, expect


def test_filter_active_todos(page: Page):
    page.goto("https://demo.playwright.dev/todomvc/#/")

    new_todo = page.get_by_placeholder("What needs to be done?")

    # Step 1: Type the first todo and press Enter
    new_todo.fill("Buy milk")
    new_todo.press("Enter")
    expect(page.get_by_text("Buy milk")).to_be_visible()

    # Step 2: Type the second todo and press Enter
    new_todo.fill("Walk dog")
    new_todo.press("Enter")
    expect(page.get_by_text("Walk dog")).to_be_visible()

    # Step 3: Type the third todo and press Enter
    new_todo.fill("Write report")
    new_todo.press("Enter")
    expect(page.get_by_text("Write report")).to_be_visible()
    expect(page.get_by_text("3 items left")).to_be_visible()

    # Step 4: Click the completion checkbox for the first todo
    buy_milk_item = page.get_by_role("listitem").filter(has_text="Buy milk")
    buy_milk_item.get_by_role("checkbox", name="Toggle Todo").check()
    expect(page.get_by_text("2 items left")).to_be_visible()

    # Step 5: Click the Active filter link
    page.get_by_role("link", name="Active").click()

    # Step 6: Count the visible todo items
    todo_items = page.get_by_test_id("todo-item")
    expect(todo_items).to_have_count(2)
    expect(page.get_by_text("Walk dog")).to_be_visible()
    expect(page.get_by_text("Write report")).to_be_visible()
    expect(page.get_by_text("Buy milk")).not_to_be_visible()
    expect(page.get_by_text("2 items left")).to_be_visible()
