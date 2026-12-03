# LIFEOS ORBIT

An AI-powered personal intelligence ecosystem built with **Python 3 + Flask**, **HTML5 + CSS3 + Vanilla JS**, **SQLite**, **Pandas / Scikit-learn**, and optional **Gemini API**.

## Implemented Modules (All 9 Active)
- **Home & Global Shell**: Collapsible Sidebar, Topbar Search, Notifications, Light/Dark Theme, Settings, Multi-user SQLite Auth
- **YOU**: Personal profile, skills, goals, documents, live insights & tasks
- **Connected Universe**: Interactive orbital Knowledge Graph linking your LIFEOS data
- **Document Intelligence**: Upload PDF, DOCX, PPTX, TXT, CSV, JPG/PNG + Summary, Extract Info, Ask Document, Translate, Notes
- **Life Compass**: Goal areas, progress sliders, weekly planner, tasks & quick add
- **LIA Space**: Conversational AI companion with chat history, file attach & document context
- **AI Create**: Generate custom SVG visuals/graphics, video storyboards, study plans & written content
- **Predictive Analysis**: Real Pandas + Scikit-learn ML pipeline (Classification/Regression + What-If Simulator)
- **Focus Bloom**: Context-linked focus timer with continuous single-plant growth & session insights
- **Mood Quest**: Mood check-in, personalized AI suggestions, playable mini-games & breathing exercises

---

## How to Run on Any New Computer (After Extracting the ZIP)

### 1. Prerequisites
- **Python 3.10+** installed (`python --version`)

### 2. Setup Environment & Install Packages (One-time)
**Windows (PowerShell):**
```powershell
cd "path\to\LIFEOS_ORBIT"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Mac / Linux (Terminal):**
```bash
cd path/to/LIFEOS_ORBIT
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure `.env` (Optional for Gemini AI features)
Copy `.env.example` to `.env` and add your Gemini API key:
```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```
*(Without `GEMINI_API_KEY`, login, SQLite storage, ML predictions, Focus Bloom, Mood Quest, and local document parsing still work!)*

### 4. Run the Application
**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe app.py
```
**Mac / Linux:**
```bash
python app.py
```
Open `http://127.0.0.1:5000` in your browser, click **Sign Up** to create an account, and start using LIFEOS ORBIT.

### 5. Run Automated Tests
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
