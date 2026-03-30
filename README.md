# StackOverflow Intelligence Agent

> **AI-powered developer assistant** built with **Google Agent Development Kit (ADK)** and **MCP Toolbox for Databases**, deployed on **Google Cloud Run**.

The agent queries BigQuery's public StackOverflow dataset (24M+ questions) in real time and provides data-driven insights about technologies, programming trends, and developer communities.

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph CloudRun["Cloud Run Container"]
        
        start["start.sh (entrypoint)"]

        subgraph MCP["MCP Toolbox Server (:5000)"]
            toolbox["genai-toolbox binary"]
            tools["tools.yaml\n4 BigQuery SQL tools"]
            toolbox --> tools
        end

        subgraph BQ["Google BigQuery"]
            dataset["bigquery-public-data\n.stackoverflow"]
        end

        subgraph API["FastAPI App (:8080)"]
            
            subgraph Main["main.py (API)"]
                endpoint["POST /chat"]
            end

            subgraph Runner["ADK Runner"]
                sdk["+ toolbox-core SDK"]
                gemini["+ Gemini 2.5 Flash"]
            end

            subgraph Frontend["Frontend"]
                static["static/index.html\n(Chat Frontend)"]
            end

            endpoint --> Runner
        end

        vertex["Vertex AI\n(Gemini LLM)"]

        %% Connections
        start --> MCP
        start --> API

        MCP -->|"SQL Queries"| BQ

        Runner --> vertex

    end
```

### Data Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as FastAPI (/chat)
    participant A as ADK Runner (Gemini 2.5 Flash)
    participant S as toolbox-core SDK
    participant M as MCP Toolbox Server (:5000)
    participant B as BigQuery (StackOverflow Dataset)

    U->>F: Send query
    F->>A: Forward request

    A->>A: Decide which tool(s) to call

    A->>S: Invoke tool via SDK
    S->>M: HTTP POST (localhost:5000)

    M->>B: Execute parameterized SQL
    B-->>M: Return structured results

    M-->>S: Tool response
    S-->>A: Parsed results

    A->>A: Analyze data + generate response

    A-->>F: Final response
    F-->>U: Formatted insights
```

---

## 📁 Project Structure

```
track2-project/
├── stackoverflow_agent/        # ADK agent package
│   ├── __init__.py             #   Package init (required by ADK)
│   └── agent.py                #   Agent definition + tool loading
│
├── mcp_toolbox/                # MCP Toolbox configuration
│   └── tools.yaml              #   BigQuery source + 4 SQL tools
│
├── static/                     # Frontend
│   └── index.html              #   Chat UI (dark theme, responsive)
│
├── main.py                     # FastAPI server (serves UI + /chat API)
├── start.sh                    # Entrypoint (starts Toolbox → then FastAPI)
├── Dockerfile                  # Container build (bundles everything)
├── requirements.txt            # Python dependencies
├── .dockerignore               # Docker build exclusions
├── .gitignore                  # Git exclusions
└── README.md                   # This file
```

---

## 🔧 Technologies Used

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **AI Agent** | [Google ADK](https://google.github.io/adk-docs/) (v1.28) | Agent orchestration framework |
| **LLM** | Gemini 2.5 Flash via [Vertex AI](https://cloud.google.com/vertex-ai) | Reasoning, tool selection, response generation |
| **MCP Server** | [MCP Toolbox for Databases](https://github.com/googleapis/genai-toolbox) (v0.23) | Serves database tools via Model Context Protocol |
| **Data Source** | [BigQuery Public Dataset](https://cloud.google.com/bigquery/public-data) | StackOverflow Q&A data (free, no setup) |
| **Web Server** | FastAPI + Uvicorn | Serves frontend + chat API |
| **Deployment** | Google Cloud Run | Serverless container hosting |
| **SDK** | [toolbox-core](https://pypi.org/project/toolbox-core/) | Python client for MCP Toolbox |

---

## 🛠️ MCP Tools

Four tools are defined in [`mcp_toolbox/tools.yaml`](mcp_toolbox/tools.yaml), each executing parameterized SQL against BigQuery:

| Tool | Description | BigQuery Table |
|------|-------------|---------------|
| `search-questions` | Search SO questions by keyword/topic | `posts_questions` |
| `get-top-answers` | Get highest-voted answers by question ID | `posts_answers` |
| `get-tag-trends` | Trending technologies by year (top 20 tags) | `posts_questions` (UNNEST tags) |
| `get-question-stats` | Aggregate stats for a technology tag | `posts_questions` |

### Example Tool Definition

```yaml
search-questions:
  kind: bigquery-sql
  source: bigquery-source
  description: Search StackOverflow questions by keyword or topic.
  statement: >
    SELECT id, title, score, view_count, answer_count, tags
    FROM `bigquery-public-data.stackoverflow.posts_questions`
    WHERE LOWER(title) LIKE CONCAT('%', LOWER(@search_term), '%')
    ORDER BY score DESC LIMIT 10
  parameters:
    - name: search_term
      type: string
      description: "The keyword or topic to search for"
```

All queries use **named parameters** (`@param`) to prevent SQL injection.

---

## 🚀 Deployment Guide

### Prerequisites

- Google Cloud Project with billing enabled
- APIs: Cloud Run, Artifact Registry, Cloud Build, Vertex AI, BigQuery
- IAM roles: `roles/aiplatform.user`, `roles/bigquery.user`, `roles/run.admin`

### Step 1 — Enable APIs

```bash
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  aiplatform.googleapis.com \
  bigquery.googleapis.com
```

### Step 2 — Create Artifact Registry (one-time)

```bash
gcloud artifacts repositories create stackoverflow-agent \
  --repository-format=docker \
  --location=us-central1
```

### Step 3 — Set Project ID in tools.yaml

```bash
export PROJECT_ID=$(gcloud config get-value project)
sed -i "s/\${PROJECT_ID}/$PROJECT_ID/g" mcp_toolbox/tools.yaml
```

### Step 4 — Create .env file

```bash
cat > .env << EOF
GOOGLE_GENAI_USE_VERTEXAI=1
GOOGLE_CLOUD_PROJECT=$PROJECT_ID
GOOGLE_CLOUD_LOCATION=us-central1
EOF
```

### Step 5 — Build Container Image

```bash
gcloud builds submit \
  --tag us-central1-docker.pkg.dev/$PROJECT_ID/stackoverflow-agent/stackoverflow-agent:latest \
  --quiet
```

### Step 6 — Deploy to Cloud Run

```bash
gcloud run deploy stackoverflow-agent \
  --image us-central1-docker.pkg.dev/$PROJECT_ID/stackoverflow-agent/stackoverflow-agent:latest \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="GOOGLE_GENAI_USE_VERTEXAI=1,GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=us-central1,TOOLBOX_URL=http://127.0.0.1:5000" \
  --memory 1Gi \
  --timeout 300 \
  --quiet
```

The command outputs your **live endpoint URL**.

---

## 💬 Usage Examples

| Query | Tools Called | What You Get |
|-------|------------|-------------|
| *"What are the trending technologies in 2023?"* | `get-tag-trends(year=2023)` | Top 20 tags ranked by question count |
| *"Search for questions about Kubernetes networking"* | `search-questions(search_term="kubernetes networking")` | Top 10 scored questions with titles, views, tags |
| *"Show me the top answers for question 54321"* | `get-top-answers(question_id=54321)` | 5 best-voted answers with text previews |
| *"How popular is Rust on StackOverflow?"* | `get-question-stats(tag="rust")` | Total questions, avg score, answer rate, date range |
| *"Compare Python vs Go"* | `get-question-stats` × 2 | Side-by-side comparison of both communities |

---

## 🔍 How It Works — Step by Step

**Example: User asks "How popular is Rust?"**

1. **Frontend** sends `POST /chat` with `{"message": "How popular is Rust?"}`
2. **FastAPI** (`main.py`) creates/retrieves a session and passes the message to the ADK `Runner`
3. **ADK Runner** sends the message + tool definitions to **Gemini 2.5 Flash** via Vertex AI
4. **Gemini** decides to call `get-question-stats(tag="rust")` 
5. **toolbox-core SDK** sends the tool call to the **MCP Toolbox server** at `localhost:5000`
6. **MCP Toolbox** executes the parameterized SQL against **BigQuery**:
   ```sql
   SELECT COUNT(*) AS total_questions,
          ROUND(AVG(score), 2) AS avg_score, ...
   FROM `bigquery-public-data.stackoverflow.posts_questions`
   WHERE LOWER(tags) LIKE '%rust%'
   ```
7. **BigQuery** returns: `{total: 42000, avg_score: 2.8, pct_answered: 78.5}`
8. **Gemini** analyzes the data and generates a formatted response
9. **FastAPI** returns the response to the frontend
10. **Frontend** renders the markdown with code blocks, tables, and emoji

---

## 🔑 Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **BigQuery public dataset** | Zero database setup, free 1TB/month query tier |
| **MCP Toolbox binary** | Official Google Cloud MCP server with connection pooling, auth, observability |
| **Parameterized SQL** | Prevents injection, tools are safe by design |
| **Bundled container** | `start.sh` runs Toolbox + FastAPI in one container — simpler than multi-service |
| **Vertex AI (not API key)** | IAM-based auth, no secrets to manage |
| **toolbox-core SDK** | Framework-agnostic client, works with ADK's `Agent(tools=...)` |
| **Custom frontend** | Full control over UX vs. ADK's default dev UI |

---

## 📜 License

This project is for educational and demonstration purposes.