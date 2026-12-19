"""The web/ front end, driven in a real browser against canned server replies.

Run with `uv run pytest -m browser` (needs `uv run playwright install chromium`
once). See conftest.py for how the server is faked. The tests find things by
`data-testid` or by the element ids in web/index.html, not by styling classes,
so a restyle does not break them.
"""

import re

import pytest
from playwright.sync_api import Page, expect

from tests.browser.fake_api import FakeApi, answer_event, citation

pytestmark = pytest.mark.browser

BASIC_PROGRESS = [
    ("search", {"term": "enhanced due diligence"}),
    (
        "read",
        {
            "document": "The AML/CFT Code 2019",
            "headers": "PART 4 - CUSTOMER DUE DILIGENCE, Enhanced measures",
        },
    ),
]


# ---- asking a question -----------------------------------------------------


def test_answer_streams_in_with_progress_markdown_and_citations(
    page: Page, api: FakeApi
):
    api.reply_with(*BASIC_PROGRESS, answer_event())
    api.open()
    api.ask("When is enhanced due diligence needed?")

    expect(page.get_by_test_id("user-turn")).to_have_text(
        "When is enhanced due diligence needed?"
    )
    # markdown becomes markup
    expect(page.get_by_test_id("assistant-turn").locator("strong")).to_have_text(
        "higher risk"
    )
    expect(page.get_by_test_id("progress").locator(".progress-label")).to_have_text(
        "Query complete · 1 search, 1 section read"
    )
    expect(page.get_by_test_id("citation")).to_have_count(1)
    # the welcome screen goes away once a question is sent, and the box empties
    expect(page.locator("#welcome")).to_have_count(0)
    expect(page.locator("#prompt-input")).to_have_value("")


def test_a_question_containing_markup_is_shown_as_text(page: Page, api: FakeApi):
    api.reply_with(answer_event())
    api.open()
    api.ask("Is <b>bold</b> & <script>alert(1)</script> ok?")
    turn = page.get_by_test_id("user-turn")
    expect(turn).to_have_text("Is <b>bold</b> & <script>alert(1)</script> ok?")
    expect(turn.locator("b, script")).to_have_count(0)


# ---- citations -------------------------------------------------------------


def test_https_citation_is_a_link_that_opens_safely_in_a_new_tab(
    page: Page, api: FakeApi
):
    api.reply_with(answer_event(citations=[citation()]))
    api.open()
    api.ask("Anything")
    card = page.get_by_test_id("citation")
    expect(card).to_have_js_property("tagName", "A")
    expect(card).to_have_attribute("href", "https://www.iomfsa.im/code.pdf")
    expect(card).to_have_attribute("target", "_blank")
    expect(card).to_have_attribute("rel", "noopener noreferrer")


# ---- failures --------------------------------------------------------------


def test_an_error_event_shows_a_message_and_puts_the_question_back(
    page: Page, api: FakeApi
):
    api.reply_with(*BASIC_PROGRESS, ("error", "query failed"))
    api.open()
    api.ask("A question worth keeping")
    expect(page.get_by_test_id("error")).to_contain_text("That request didn't complete")
    expect(page.locator("#prompt-input")).to_have_value("A question worth keeping")
    expect(page.locator("#prompt-form button[type=submit]")).to_be_enabled()
    expect(page.locator("#reset-button")).to_be_enabled()
    # how far the agent got stays visible, marked as failed
    progress = page.get_by_test_id("progress")
    expect(progress.locator(".progress-label")).to_have_text(
        "Query failed · 1 search, 1 section read"
    )
    expect(progress).to_have_class(re.compile(r"\bfailed\b"))


# ---- reset -----------------------------------------------------------------


def test_reset_clears_the_server_session_and_the_page(page: Page, api: FakeApi):
    api.reply_with(answer_event())
    api.open()
    api.ask("Anything")
    expect(page.get_by_test_id("citation")).to_have_count(1)
    resets_before = len(api.resets)

    page.locator("#reset-button").click()

    expect(page.get_by_test_id("citation")).to_have_count(0)
    expect(page.get_by_test_id("user-turn")).to_have_count(0)
    expect(page.locator("#welcome")).to_be_visible()
    assert len(api.resets) == resets_before + 1
    assert api.resets[-1]["session_id"] == page.evaluate(
        "localStorage.getItem('session_id')"
    )


# ---- safety ----------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason=(
        "known gap: web/app.js puts marked.parse(answer) into innerHTML with no "
        "sanitiser, so HTML in an answer runs. Remove this marker once the answer "
        "is sanitised (for example with DOMPurify) and this test passes."
    ),
)
def test_html_in_an_answer_does_not_run(page: Page, api: FakeApi):
    api.reply_with(
        answer_event(
            'Look: <img src="x" onerror="window.__ran = true"> and '
            "<script>window.__ran = true</script>"
        )
    )
    api.open()
    api.ask("Anything")
    expect(page.get_by_test_id("assistant-turn")).to_be_visible()
    page.wait_for_timeout(300)  # an onerror handler fires as soon as the image fails
    assert page.evaluate("window.__ran === true") is False


def test_html_in_a_citation_is_shown_as_text(page: Page, api: FakeApi):
    markup = '<img src="x" onerror="window.__ran = true">'
    api.reply_with(
        answer_event(
            citations=[citation(document=markup, headers=[markup], relevance=markup)]
        )
    )
    api.open()
    api.ask("Anything")
    card = page.get_by_test_id("citation")
    expect(card).to_contain_text(markup)
    expect(card.locator("img")).to_have_count(0)
    page.wait_for_timeout(300)
    assert page.evaluate("window.__ran === true") is False
