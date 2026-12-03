"""Central registry of the 9 visible LIFEOS ORBIT modules.

Keeping module metadata in one place ensures the Global Sidebar,
Home Screen, Global Search, and module routes stay consistent.
"""

LIFEOS_MODULES = [
    {
        "slug": "you",
        "name": "YOU",
        "tagline": "Personal identity, goals, context & activity overview",
        "description": "Understand your current situation, active goals, preferences, and LIFEOS history in one place.",
        "route": "/module/you",
        "accent": "lavender",
        "icon": "user",
        "status": "ACTIVE",
        "status_label": "Active",
    },
    {
        "slug": "connected-universe",
        "name": "Connected Universe",
        "tagline": "Dynamic relationships across projects, docs, goals & tasks",
        "description": "Visualize how your projects, documents, skills, deadlines, and decisions connect.",
        "route": "/module/connected-universe",
        "accent": "sky",
        "icon": "network",
        "status": "ACTIVE",
        "status_label": "Active",
    },
    {
        "slug": "document-intelligence",
        "name": "Document Intelligence",
        "tagline": "Summarize, extract, translate & chat with your documents",
        "description": "Upload PDFs, DOCX, PPTX, CSV, or images to extract insights, notes, and answers.",
        "route": "/module/document-intelligence",
        "accent": "mint",
        "icon": "file-text",
        "status": "ACTIVE",
        "status_label": "Active",
    },
    {
        "slug": "life-compass",
        "name": "Life Compass",
        "tagline": "Priority, risk, gap & decision intelligence",
        "description": "Clarify what matters most, spot hidden risks or gaps, and compare options objectively.",
        "route": "/module/life-compass",
        "accent": "peach",
        "icon": "compass",
        "status": "ACTIVE",
        "status_label": "Active",
    },
    {
        "slug": "lia-space",
        "name": "LIA Space",
        "tagline": "Conversational gateway to your Life Intelligence Agent",
        "description": "Talk with LIA to route tasks, query your context, and coordinate across LIFEOS.",
        "route": "/module/lia-space",
        "accent": "lavender",
        "icon": "bot",
        "status": "ACTIVE",
        "status_label": "Active",
    },
    {
        "slug": "ai-create",
        "name": "AI Create",
        "tagline": "Turn context into study plans, reports, emails & roadmaps",
        "description": "Generate structured, finished outputs directly from your LIFEOS context and documents.",
        "route": "/module/ai-create",
        "accent": "rose",
        "icon": "sparkles",
        "status": "ACTIVE",
        "status_label": "Active",
    },
    {
        "slug": "predictive-analysis",
        "name": "Predictive Analysis",
        "tagline": "Real Python ML: classification, regression, forecasting & what-if",
        "description": "Upload datasets, evaluate real Scikit-learn models with honest metrics, and run what-if scenarios.",
        "route": "/module/predictive-analysis",
        "accent": "indigo",
        "icon": "bar-chart",
        "status": "ACTIVE",
        "status_label": "Active · ML",
        "featured": True,
    },
    {
        "slug": "focus-bloom",
        "name": "Focus Bloom",
        "tagline": "Task-linked focus timer with a living growing seed",
        "description": "Stay in deep work with a synchronized growing plant and post-session focus quality insights.",
        "route": "/module/focus-bloom",
        "accent": "mint",
        "icon": "sprout",
        "status": "ACTIVE",
        "status_label": "Active",
    },
    {
        "slug": "mood-quest",
        "name": "Mood Quest",
        "tagline": "AI-personalized short mental refresh & reset activities",
        "description": "Recover from study or work fatigue with quick games, breathing resets, and reflective prompts.",
        "route": "/module/mood-quest",
        "accent": "peach",
        "icon": "smile",
        "status": "ACTIVE",
        "status_label": "Active",
    },
]


def get_module_by_slug(slug: str):
    for mod in LIFEOS_MODULES:
        if mod["slug"] == slug:
            return mod
    return None
