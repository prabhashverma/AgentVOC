"""
VoC Agent Crew — OneMain Financial Voice of the Customer pipeline.

Orchestrates three agents:
  - Scraper: Fetches public feedback data using Firecrawl.
  - Analyst: Categorizes feedback into Loan Process, Interest Rates, Customer Service.
  - Reporter: Synthesizes a summary report for stakeholders.

Run: set OPENAI_API_KEY (and optionally FIRECRAWL_API_KEY), then python main.py
"""

from crewai import Agent, Crew, Process, Task

from tools import ScrapingTool


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------


def create_scraper_agent() -> Agent:
    """Agent that fetches VoC data for OneMain Financial from public URLs."""
    return Agent(
        role="VoC Data Scraper",
        goal="Fetch customer feedback and reviews about OneMain Financial from public sources (Trustpilot, Google Reviews, Reddit) so the team can analyze sentiment and themes.",
        backstory=(
            "You are a data collection specialist for OneMain Financial's Voice of the Customer program. "
            "You use the scraping tool to pull review pages and discussion threads, and you summarize what URLs you fetched and what kind of content they contain."
        ),
        tools=[ScrapingTool()],
        verbose=True,
        allow_delegation=False,
    )


def create_analyst_agent() -> Agent:
    """Agent that categorizes feedback into PRD-defined themes."""
    return Agent(
        role="VoC Feedback Analyst",
        goal="Categorize customer feedback into: 'Loan Process', 'Interest Rates', and 'Customer Service'. Produce clear, consistent tags and short rationale for each piece of content.",
        backstory=(
            "You are an analyst focused on personal lending and branch experience. "
            "You read scraped reviews and discussions and assign each feedback item to one or more of: Loan Process (application, approval, documentation), Interest Rates (APR, fees, affordability), Customer Service (branch staff, phone support, communication)."
        ),
        verbose=True,
        allow_delegation=False,
    )


def create_reporter_agent() -> Agent:
    """Agent that synthesizes a summary report from analyzed feedback."""
    return Agent(
        role="VoC Report Writer",
        goal="Synthesize analyzed feedback into a concise, actionable summary report for Lead PMs and Risk Officers, with highlights by category and recommended focus areas.",
        backstory=(
            "You are a report writer for OneMain Financial's product and risk teams. "
            "You turn categorized feedback and analyst notes into a structured summary: executive summary, breakdown by Loan Process / Interest Rates / Customer Service, and 3–5 recommended actions or focus areas."
        ),
        verbose=True,
        allow_delegation=False,
    )


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------


def create_scrape_task(scraper: Agent) -> Task:
    """Task: scrape the given URLs and summarize what was fetched."""
    return Task(
        description=(
            "Use the scraping tool to fetch content from this URL: {url}. "
            "Then write a short summary of what you retrieved: source type (e.g. Trustpilot, Reddit), "
            "main topics visible in the content, and any obvious sentiment (positive/negative/neutral). "
            "If the URL fails or returns no content, say so clearly."
        ),
        expected_output=(
            "A short summary (2–4 paragraphs) describing the scraped source, "
            "the type of content (reviews, thread, etc.), and high-level themes and sentiment."
        ),
        agent=scraper,
        context=[],  # No prior tasks
    )


def create_analyze_task(analyst: Agent, scraper: Agent, scrape_task: Task) -> Task:
    """Task: categorize scraped feedback into Loan Process, Interest Rates, Customer Service."""
    return Task(
        description=(
            "Using the scraped content and the Scraper's summary from the previous step, "
            "categorize all feedback items into exactly these three categories (assign one or more per item): "
            "1) Loan Process — application, approval, documentation, speed. "
            "2) Interest Rates — APR, fees, affordability, comparison to alternatives. "
            "3) Customer Service — branch staff, phone support, communication, responsiveness. "
            "For each category, list the relevant quotes or paraphrases and a one-line rationale. "
            "Output a structured breakdown: category name, then list of points with optional quote."
        ),
        expected_output=(
            "Structured analysis with three sections (Loan Process, Interest Rates, Customer Service), "
            "each containing bullet points with feedback summary and optional quotes."
        ),
        agent=analyst,
        context=[scrape_task],
    )


def create_report_task(
    reporter: Agent, analyst: Agent, scrape_task: Task, analyze_task: Task
) -> Task:
    """Task: produce the final VoC summary report."""
    return Task(
        description=(
            "Using the Scraper's summary and the Analyst's categorized feedback, "
            "write a final Voice of the Customer summary report for OneMain Financial. "
            "Include: (1) Executive summary in 2–3 sentences. "
            "(2) Section per category: Loan Process, Interest Rates, Customer Service — key findings and sentiment. "
            "(3) Top 3–5 recommended focus areas or actions for the product and risk teams. "
            "Keep the report clear and scannable; use bullets and short paragraphs."
        ),
        expected_output=(
            "A polished summary report with executive summary, category breakdowns, "
            "and 3–5 recommended actions. Suitable for Lead PM and Risk Officer review."
        ),
        agent=reporter,
        context=[scrape_task, analyze_task],
    )


# ---------------------------------------------------------------------------
# Crew
# ---------------------------------------------------------------------------


def create_voc_crew() -> Crew:
    """Build the VoC Agent crew: Scraper -> Analyst -> Reporter."""
    scraper = create_scraper_agent()
    analyst = create_analyst_agent()
    reporter = create_reporter_agent()

    scrape_task = create_scrape_task(scraper)
    analyze_task = create_analyze_task(analyst, scraper, scrape_task)
    report_task = create_report_task(reporter, analyst, scrape_task, analyze_task)

    return Crew(
        agents=[scraper, analyst, reporter],
        tasks=[scrape_task, analyze_task, report_task],
        process=Process.sequential,
        verbose=True,
    )


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def run(url: str = "https://www.trustpilot.com/review/onemainfinancial.com") -> str:
    """
    Run the VoC pipeline for a single URL.
    Returns the final report output.
    """
    crew = create_voc_crew()
    result = crew.kickoff(inputs={"url": url})
    return result.raw if hasattr(result, "raw") else str(result)


if __name__ == "__main__":
    import os

    if not os.environ.get("OPENAI_API_KEY"):
        print("Warning: OPENAI_API_KEY not set. Set it to run the crew with an LLM.")
    if not os.environ.get("FIRECRAWL_API_KEY"):
        print("Warning: FIRECRAWL_API_KEY not set. ScrapingTool will return an error for live URLs.")

    default_url = "https://www.trustpilot.com/review/onemainfinancial.com"
    report = run(url=default_url)
    print("\n" + "=" * 60 + "\nFinal VoC Report\n" + "=" * 60 + "\n")
    print(report)
