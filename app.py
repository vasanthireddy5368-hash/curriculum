from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import requests
import json
import time
import io
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# ─────────────────────────────────────────────
#  APP CONFIG
# ─────────────────────────────────────────────
app = FastAPI(title="GenAI Curriculum Generator", version="1.0.0")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

MODEL_ID       = "granite3.3:2b"
OLLAMA_API_URL = "http://localhost:11434/api/generate"

print("=" * 60)
print(f"  Model    : {MODEL_ID}")
print(f"  Endpoint : {OLLAMA_API_URL}")
print(f"  Running locally via Ollama")
print("=" * 60)


# ─────────────────────────────────────────────
#  REQUEST SCHEMA
# ─────────────────────────────────────────────
class CurriculumRequest(BaseModel):
    skill: str
    level: str
    semesters: int
    weekly_hours: str = "20-25"
    industry_focus: str = "General Tech"


# ─────────────────────────────────────────────
#  OLLAMA INTEGRATION
# ─────────────────────────────────────────────
def call_ollama(prompt: str) -> str | None:
    """Send a prompt to the local Ollama / Granite model."""
    try:
        response = requests.post(
            OLLAMA_API_URL,
            json={
                "model": MODEL_ID,
                "prompt": prompt,
                "stream": False,
                "temperature": 0.5,
            },
            timeout=120,
        )
        if response.status_code == 200:
            return response.json().get("response", "").strip()
        print(f"Ollama Error: {response.status_code}")
        return None
    except requests.exceptions.ConnectionError:
        print("Could not connect to Ollama. Run: ollama serve")
        return None
    except requests.exceptions.Timeout:
        print("Ollama request timed out")
        return None


# ─────────────────────────────────────────────
#  CURRICULUM GENERATION ENGINE
# ─────────────────────────────────────────────
def generate_complete_curriculum_batch(
    skill: str, level: str, semesters: int, industry_focus: str
) -> dict:
    """Ask the AI for the full curriculum in one JSON payload.
    Falls back to a deterministic structure if the model is unavailable."""
    courses_per_sem = 3
    total_courses   = semesters * courses_per_sem

    prompt = f"""You are an expert curriculum designer. Generate a complete {semesters}-semester {level} curriculum for {skill} with {industry_focus} industry focus.

Return ONLY valid JSON in this exact format (no explanation, no markdown):
{{
  "semesters": [
    {{
      "semester_number": 1,
      "courses": [
        {{
          "course_name": "Course Title",
          "course_code": "XX101",
          "credits": 4,
          "weekly_hours": 3,
          "description": "Brief course description.",
          "topics": ["Topic 1", "Topic 2", "Topic 3", "Topic 4", "Topic 5"]
        }}
      ]
    }}
  ]
}}

Requirements:
- Exactly {semesters} semesters
- Exactly {courses_per_sem} courses per semester ({total_courses} total)
- Topics should progress from foundational to advanced
- All courses must be relevant to {skill} and {industry_focus}
- Course codes: first 2 letters of skill + semester number + course index (e.g., ML101)
- Descriptions 1-2 sentences

Return ONLY the JSON object."""

    raw = call_ollama(prompt)

    # Parse AI response
    if raw:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = "\n".join(cleaned.split("\n")[1:])
        if cleaned.endswith("```"):
            cleaned = "\n".join(cleaned.split("\n")[:-1])
        try:
            data = json.loads(cleaned)
            if "semesters" in data and len(data["semesters"]) == semesters:
                return data
        except json.JSONDecodeError:
            pass

    # Fallback: deterministic curriculum
    print("AI unavailable – using deterministic fallback curriculum")
    return _fallback_curriculum(skill, level, semesters, industry_focus)


def _fallback_curriculum(skill: str, level: str, semesters: int, industry_focus: str) -> dict:
    """Build a rule-based curriculum when Ollama is offline."""
    prefix = (skill[:2]).upper()

    topic_bank = {
        "Machine Learning": [
            ["Supervised Learning", "Unsupervised Learning", "Model Evaluation", "Overfitting & Regularization", "Feature Engineering"],
            ["Neural Networks Basics", "Backpropagation", "Activation Functions", "Optimizers", "TensorFlow Basics"],
            ["CNNs", "Image Classification", "Transfer Learning", "Object Detection", "Data Augmentation"],
            ["RNNs", "LSTMs", "Sequence Modelling", "Text Classification", "Word Embeddings"],
            ["Reinforcement Learning", "Q-Learning", "Policy Gradients", "Actor-Critic", "OpenAI Gym"],
            ["MLOps", "Model Deployment", "Docker", "CI/CD Pipelines", "Model Monitoring"],
            ["NLP Fundamentals", "Transformers", "BERT", "GPT Fine-Tuning", "RAG Systems"],
            ["Ethics in AI", "Bias & Fairness", "Explainability", "Governance", "Responsible AI"],
        ],
        "Web Development": [
            ["HTML5 Semantics", "CSS3 Layouts", "Flexbox", "CSS Grid", "Responsive Design"],
            ["JavaScript ES6+", "DOM Manipulation", "Event Loop", "Promises", "Async/Await"],
            ["React Fundamentals", "JSX", "Props & State", "Hooks", "Component Lifecycle"],
            ["Node.js", "Express.js", "REST APIs", "Middleware", "Authentication"],
            ["SQL Databases", "PostgreSQL", "ORMs", "Migrations", "Query Optimization"],
            ["MongoDB", "Mongoose", "NoSQL Design", "Aggregation Pipeline", "Atlas"],
            ["Docker", "CI/CD", "AWS Basics", "Deployment", "Performance Optimization"],
            ["Testing", "Jest", "Cypress", "TDD", "Code Review Practices"],
        ],
        "Python": [
            ["Python Syntax", "Data Types", "Control Flow", "Functions", "Modules"],
            ["OOP Concepts", "Classes", "Inheritance", "Decorators", "Context Managers"],
            ["NumPy", "Pandas", "Data Manipulation", "Indexing", "Merging DataFrames"],
            ["Matplotlib", "Seaborn", "Plotly", "Statistical Visualization", "Dashboards"],
            ["Web Scraping", "BeautifulSoup", "Selenium", "APIs", "Data Collection"],
            ["Machine Learning with Scikit-learn", "Pipelines", "Model Selection", "Evaluation Metrics", "Deployment"],
            ["FastAPI", "Flask", "REST API Development", "Authentication", "Databases"],
            ["Testing", "Pytest", "Debugging", "Performance Profiling", "Best Practices"],
        ],
    }

    generic_topics = [
        [f"{skill} Foundations", "Core Concepts", "Environment Setup", "Best Practices", "Tools Overview"],
        [f"Intermediate {skill}", "Data Structures", "Algorithms", "Design Patterns", "Problem Solving"],
        [f"Advanced {skill}", "System Design", "Scalability", "Performance", "Security"],
        [f"{skill} Applications", "Real-world Projects", "Case Studies", "Industry Standards", "Capstone Prep"],
        [f"{skill} Specialization", "Research Methods", "Innovation", "Leadership", "Presentation Skills"],
        [f"{skill} Capstone", "Project Development", "Testing", "Deployment", "Final Presentation"],
        [f"{skill} Deep Dive", "Advanced Topics", "Expert Techniques", "Optimization", "Future Trends"],
        [f"{skill} Mastery", "Thesis Preparation", "Research Paper", "Peer Review", "Defense"],
    ]

    bank = topic_bank.get(skill, generic_topics)
    while len(bank) < semesters * 3:
        bank.extend(generic_topics)

    course_names_base = [
        f"Introduction to {skill}",
        f"Core {skill} Concepts",
        f"Applied {skill}",
        f"Advanced {skill} Techniques",
        f"{skill} Systems Design",
        f"{skill} & {industry_focus}",
        f"{skill} Research Methods",
        f"{skill} Project Workshop",
        f"Emerging Topics in {skill}",
        f"{skill} Capstone Project",
    ]

    semesters_data = []
    topic_idx = 0
    for s in range(1, semesters + 1):
        courses = []
        for c in range(1, 4):
            name_idx = (s - 1) * 3 + (c - 1)
            cname = course_names_base[name_idx % len(course_names_base)]
            topics = bank[topic_idx % len(bank)]
            topic_idx += 1
            courses.append({
                "course_name": cname,
                "course_code": f"{prefix}{s}{c:02d}",
                "credits": 4,
                "weekly_hours": 3,
                "description": f"Comprehensive study of {cname.lower()} with emphasis on {industry_focus} applications.",
                "topics": topics,
            })
        semesters_data.append({"semester_number": s, "courses": courses})

    return {"semesters": semesters_data}


def generate_curriculum_optimized(
    skill: str, level: str, semesters: int, weekly_hours: str, industry_focus: str
) -> dict:
    print(f"\n▶ Generating {semesters}-semester {skill} curriculum…")
    start = time.time()

    curriculum_data = generate_complete_curriculum_batch(skill, level, semesters, industry_focus)

    curriculum = {
        "skill": skill,
        "level": level,
        "weekly_hours": weekly_hours or "20-25",
        "industry_focus": industry_focus or "General Tech",
        "semesters": curriculum_data.get("semesters", []),
        "capstone_project": f"Complete {skill} Capstone Project",
    }

    elapsed = time.time() - start
    print(f"■ Curriculum generated in {elapsed:.2f}s")
    return curriculum


# ─────────────────────────────────────────────
#  PDF GENERATION
# ─────────────────────────────────────────────
def generate_pdf(curriculum: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    story = []
    styles = getSampleStyleSheet()

    PURPLE = colors.HexColor("#6366f1")
    DARK   = colors.HexColor("#1e1b4b")
    LIGHT  = colors.HexColor("#f5f3ff")
    GRAY   = colors.HexColor("#6b7280")

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=26,
        textColor=PURPLE,
        spaceAfter=6,
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontSize=10,
        textColor=GRAY,
        spaceAfter=18,
        alignment=TA_CENTER,
    )
    sem_style = ParagraphStyle(
        "Semester",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=DARK,
        spaceBefore=16,
        spaceAfter=8,
        fontName="Helvetica-Bold",
    )

    story.append(Paragraph(f"{curriculum['skill']} Learning Plan", title_style))
    story.append(
        Paragraph(
            f"<b>Level:</b> {curriculum['level']}  |  "
            f"<b>Weekly Hours:</b> {curriculum['weekly_hours']}  |  "
            f"<b>Industry Focus:</b> {curriculum['industry_focus']}",
            meta_style,
        )
    )

    for sem in curriculum.get("semesters", []):
        sn = sem["semester_number"]
        story.append(Paragraph(f"Semester {sn}", sem_style))

        table_data = [["Course Name", "Code", "Credits", "Topics"]]
        for course in sem.get("courses", []):
            topics_text = ", ".join(course.get("topics", []))
            table_data.append([
                Paragraph(course["course_name"], styles["Normal"]),
                course["course_code"],
                f"{course['credits']} Cr",
                Paragraph(topics_text, styles["Normal"]),
            ])

        col_widths = [2.0 * inch, 0.8 * inch, 0.7 * inch, 3.5 * inch]
        table = Table(table_data, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0),  PURPLE),
            ("TEXTCOLOR",     (0, 0), (-1, 0),  colors.white),
            ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, 0),  10),
            ("ALIGN",         (0, 0), (-1, -1), "LEFT"),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, LIGHT]),
            ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ]))
        story.append(table)
        story.append(Spacer(1, 0.1 * inch))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Capstone Project", sem_style))
    story.append(Paragraph(curriculum.get("capstone_project", ""), styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()


# ─────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/generate-curriculum")
async def api_generate_curriculum(req: CurriculumRequest):
    if not req.skill or not req.level:
        raise HTTPException(status_code=400, detail="skill and level are required")
    if not (2 <= req.semesters <= 8):
        raise HTTPException(status_code=400, detail="semesters must be between 2 and 8")

    curriculum = generate_curriculum_optimized(
        req.skill, req.level, req.semesters, req.weekly_hours, req.industry_focus
    )
    return JSONResponse(content={"status": "success", "curriculum": curriculum})


@app.post("/api/download-pdf")
async def api_download_pdf(req: Request):
    body = await req.json()
    curriculum = body.get("curriculum")
    if not curriculum:
        raise HTTPException(status_code=400, detail="curriculum data is required")

    pdf_bytes = generate_pdf(curriculum)
    filename  = f"{curriculum.get('skill', 'curriculum').replace(' ', '_')}-curriculum.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "model": MODEL_ID,
        "provider": "ollama-local",
        "timestamp": time.time(),
    }


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 60)
    print("  GenAI Curriculum Generator  –  FastAPI + Granite 3.3 2B")
    print("=" * 60)
    print("  Server  : http://localhost:8000")
    print("  API     : http://localhost:8000/api/generate-curriculum")
    print("  Health  : http://localhost:8000/health")
    print("  Docs    : http://localhost:8000/docs")
    print("  Make sure Ollama is running: ollama serve")
    print("=" * 60 + "\n")
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)