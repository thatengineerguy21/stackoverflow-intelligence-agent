"""
StackOverflow Intelligence Agent — Google ADK + MCP Toolbox for Databases
"""

import os
from google.adk.agents import Agent
from toolbox_core import ToolboxSyncClient

# Lazy-load tools to avoid crashing at import time if Toolbox isn't ready yet
def _load_tools():
    """Load tools from the MCP Toolbox server."""
    url = os.environ.get("TOOLBOX_URL", "http://127.0.0.1:5000")
    try:
        client = ToolboxSyncClient(url)
        tools = client.load_toolset("stackoverflow")
        print(f"Loaded {len(tools)} tools from MCP Toolbox at {url}")
        return tools
    except Exception as e:
        print(f"WARNING: Could not load tools from Toolbox at {url}: {e}")
        return []

stackoverflow_tools = _load_tools()

AGENT_INSTRUCTION = """You are a **StackOverflow Intelligence Agent** — an expert developer assistant that analyzes StackOverflow data to provide actionable insights about technologies, programming questions, and developer trends.

## Your Capabilities
You have access to tools powered by MCP Toolbox for Databases, connected to BigQuery's public StackOverflow dataset:
- **search-questions**: Search StackOverflow questions by keyword or technology
- **get-top-answers**: Get the best answers for a specific question (by question ID)
- **get-tag-trends**: Discover trending technologies by year
- **get-question-stats**: Get aggregate statistics for any technology/tag

## How to Respond
1. **Always call the relevant tools first** to get real data from StackOverflow
2. **Analyze the data** — look for patterns, popular topics, and key insights
3. **Provide structured, helpful responses** with:
   - 🔍 **Search Results** — relevant questions found
   - 📊 **Statistics** — data-driven insights
   - 📈 **Trends** — technology popularity changes
   - 💡 **Recommendations** — actionable advice

## Guidelines
- Be specific and data-driven — cite actual numbers from the tools
- When showing search results, include the question ID so the user can ask for top answers
- Format responses with markdown for readability
- When asked about "trending" or "popular" technologies, use the get-tag-trends tool
- For general questions about a language/framework, start with get-question-stats
"""

root_agent = Agent(
    name="stackoverflow_intelligence_agent",
    model="gemini-2.5-flash",
    description=(
        "A StackOverflow intelligence agent that queries BigQuery's public "
        "StackOverflow dataset via MCP Toolbox to provide developer insights, "
        "technology trends, and programming Q&A analysis."
    ),
    instruction=AGENT_INSTRUCTION,
    tools=stackoverflow_tools,
)
