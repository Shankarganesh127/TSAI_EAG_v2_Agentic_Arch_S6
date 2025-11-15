# 🧠 Teacher Agent - 4 Cognitive Stages Architecture

An intelligent AI teaching agent that uses **4 cognitive stages** (Perception → Memory → Decision → Action) to provide personalized, interactive learning experiences.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [4 Cognitive Stages](#4-cognitive-stages)
- [Project Structure](#project-structure)
- [Key Features](#key-features)
- [Installation](#installation)
- [Usage](#usage)
- [How It Works](#how-it-works)
- [Teaching Flow](#teaching-flow)
- [Technologies](#technologies)

---

## 🎯 Overview

The Teacher Agent is a sophisticated AI-powered educational system that orchestrates **4 cognitive stages** in every interaction:

1. **🔍 PERCEPTION** - Analyzes user input and extracts meaningful facts
2. **💾 MEMORY** - Stores and recalls user information for personalization
3. **🎯 DECISION** - Makes context-aware decisions based on perception and memory
4. **🚀 ACTION** - Executes teaching interactions and responses

The agent adapts to each student's learning style, interests, and pace by maintaining a rich understanding of the user through these cognitive stages.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   teacher_agent.py                          │
│                  (MAIN ORCHESTRATOR)                        │
│                                                             │
│  • System prompt & teaching flow                            │
│  • Orchestrates 4 cognitive stages                          │
│  • Main iteration loop                                      │
│  • LLM interaction management                               │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Stage 1: PERCEPTION                                 │   │
│  │  → Extract facts from user input                     │   │
│  │  → Understand user perspective                       │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Stage 2: MEMORY                                     │   │
│  │  → Retrieve stored facts                             │   │
│  │  → Build memory context                              │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Stage 3: DECISION                                   │   │
│  │  → Analyze context                                   │   │
│  │  → Make informed decisions                           │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Stage 4: ACTION                                     │   │
│  │  → Execute teaching interactions                     │   │
│  │  → Handle user responses                             │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└───────────────────┬─────────────────────────────────────────┘
                    │ uses helpers from
                    ▼
┌─────────────────────────────────────────────────────────────┐
│                      action.py                              │
│                  (HELPER METHODS)                           │
│                                                             │
│  • Stage 1 Helpers: Perception methods                      │
│  • Stage 2 Helpers: Memory methods                          │
│  • Stage 3 Helpers: Decision methods                        │
│  • Stage 4 Helpers: Action execution methods                │
│                                                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   perception.py                             │
│                                                             │
│  • PerceptionSchema class                                   │
│  • LLM-based fact extraction                                │
│  • User perspective analysis                                │
│  • Automatic fact storage                                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     memory.py                               │
│                                                             │
│  • memory class                                             │
│  • Generic fact storage                                     │
│  • Fact retrieval                                           │
│  • JSON persistence (optional)                              │
│                                                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    decision.py                              │
│                                                             │
│  • Context-aware decision making                            │
│  • Prompt enrichment                                        │
│  • Intent classification                                    │
│  • Action recommendations                                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🧠 4 Cognitive Stages

### Stage 1: 🔍 PERCEPTION

**Purpose**: Understand the user by extracting facts and analyzing their perspective.

**Process**:
- Receives user input (text responses, questions, statements)
- Uses LLM to intelligently extract meaningful facts
- Automatically stores facts in memory
- Analyzes user's learning style, interests, and motivations

**Example**:
```
User: "I'm 12 years old and love space and rockets!"

Perception extracts:
- Age: 12 years old
- Interest: space
- Interest: rockets
- Enthusiasm level: high

Perspective analysis:
"User shows strong enthusiasm for STEM topics, particularly aerospace.
Teaching should use space-related examples."
```

### Stage 2: 💾 MEMORY

**Purpose**: Maintain a persistent understanding of the user across the entire session.

**Process**:
- Stores facts extracted by Perception
- Retrieves relevant facts for context
- Builds memory context for LLM prompts
- Enables personalization

**Example**:
```
Stored facts:
1. Age: 12 years old
2. Interest: space
3. Interest: rockets
4. Wants to learn: physics
5. Favorite subject: science

Memory provides this context to every decision and action.
```

### Stage 3: 🎯 DECISION

**Purpose**: Make informed, context-aware decisions about what to teach and how.

**Process**:
- Analyzes current teaching phase
- Considers user's stored profile (from Memory)
- Incorporates user perspective (from Perception)
- Classifies user intent (asking question, wants to learn, needs help, etc.)
- Recommends next action
- Enriches prompts with full context

**Example**:
```
Decision input:
- User asked: "Can you explain gravity?"
- Memory: User is 12, loves space
- Phase: explanation

Decision output:
- Intent: asking_question
- Decision: "Explain gravity using space examples (rockets, planets)"
- Enriched prompt: "User is 12 and fascinated by space. Use rocket
  and planet examples when explaining gravity..."
```

### Stage 4: 🚀 ACTION

**Purpose**: Execute the teaching interaction based on decisions made.

**Process**:
- Executes tool calls (get user input, store data, send email, etc.)
- Handles different action types:
  - `get_user_input` - Conversational interaction with perception
  - `store_candidate_data` - Save user profile
  - `exit_session` - Manage phase transitions
  - `send_report_email` - Send learning reports
- Manages teaching phase transitions
- Tracks conversation state

**Example**:
```
Action: get_user_input
Prompt: "Great question! Let me explain gravity using rockets..."
User responds → loops back to Stage 1 (Perception)
```

---

## 📁 Project Structure

```
EAG_v2_Agentic_Arch_S6/
├── teacher_agent.py          # 🎯 MAIN: Orchestrates 4 cognitive stages
├── action.py                 # 🛠️ Helper methods for all 4 stages
├── perception.py             # 🔍 LLM-based fact extraction & analysis
├── memory.py                 # 💾 Fact storage and retrieval
├── decision.py               # 🎯 Context-aware decision making
├── teacher_mcp_server.py     # 🔌 MCP server for tools
├── main.py                   # 🚀 Alternative entry point
├── pyproject.toml            # 📦 Project dependencies
├── .env                      # 🔑 API keys (GEMINI_API_KEY)
├── README.md                 # 📖 This file
└── candidates_memory.json    # 💾 Persistent storage (auto-generated)
```

---

## ✨ Key Features

### 🎓 Personalized Teaching
- Adapts to user's age, interests, and learning style
- Uses examples relevant to user's preferences
- Adjusts explanation complexity automatically

### 🧠 Intelligent Memory
- Remembers all user facts across the session
- Uses memory to personalize every interaction
- No repeated questions - builds on previous knowledge

### 🤖 LLM-Powered Intelligence
- **Google Gemini 2.0 Flash Exp** for natural language understanding
- Automatic fact extraction from conversations
- Context-aware responses

### 📊 Structured Teaching Flow
1. **User Info Collection** - Optional conversational get-to-know phase
2. **Introduction** - Topic selection
3. **Explanation** - Step-by-step teaching with understanding checks
4. **Quiz** - Interactive assessment
5. **Report** - Final summary emailed to user

### 🔄 Continuous Learning Loop
Each iteration runs through all 4 cognitive stages:
```
User Input → Perception → Memory → Decision → Action → User Input → ...
```

---

## 🚀 Installation

### Prerequisites
- Python 3.8+
- UV package manager (or pip)
- Google Gemini API key

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd EAG_v2_Agentic_Arch_S6
```

2. **Install dependencies**
```bash
# Using UV (recommended)
uv pip install -e .

# Or using pip
pip install -r requirements.txt
```

3. **Set up environment variables**
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
MAX_ITERATIONS=20
```

4. **Get Google Gemini API Key**
- Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
- Create a new API key
- Add it to your `.env` file

---

## 📖 Usage

### Running the Teacher Agent

```bash
python teacher_agent.py
```

### Example Interaction

```
============================================================
              🧠 TEACHER AGENT INITIALIZED
============================================================

   This agent orchestrates 4 COGNITIVE STAGES in each iteration:

   1️⃣  PERCEPTION  → Extract facts & understand user perspective
   2️⃣  MEMORY      → Store & recall user information
   3️⃣  DECISION    → Context-aware decision making
   4️⃣  ACTION      → Execute teaching interactions

============================================================

======================================================================
                          ITERATION 1
======================================================================

──────────────────────────────────────────────────────────────────────
🔄 COGNITIVE STAGE 1: PERCEPTION
──────────────────────────────────────────────────────────────────────
   ⏭️  No user input to analyze

──────────────────────────────────────────────────────────────────────
💾 COGNITIVE STAGE 2: MEMORY
──────────────────────────────────────────────────────────────────────
   📭 No facts stored yet

──────────────────────────────────────────────────────────────────────
🎯 COGNITIVE STAGE 3: DECISION
──────────────────────────────────────────────────────────────────────
   ⏭️  First iteration - no decision needed

──────────────────────────────────────────────────────────────────────
🚀 COGNITIVE STAGE 4: ACTION EXECUTION
──────────────────────────────────────────────────────────────────────
   🔧 Executing action: get_user_input
   💬 Getting user input...

Hello! I'm Teacher Agent, your personal AI tutor. What should I call you?
> Alex

   ✅ User responded: 'Alex'

──────────────────────────────────────────────────────────────────────
🔄 COGNITIVE STAGE 1: PERCEPTION
──────────────────────────────────────────────────────────────────────
   📝 Processing user input: 'Alex'
   ✅ Extracted 1 facts
   🧠 Perspective: User prefers to be called Alex...

──────────────────────────────────────────────────────────────────────
💾 COGNITIVE STAGE 2: MEMORY
──────────────────────────────────────────────────────────────────────
   ✅ Retrieved 1 stored facts:
      1. User prefers to be called Alex

...
```

---

## 🔄 How It Works

### Main Loop Flow

```python
# In teacher_agent.py

while True:
    # STAGE 1: PERCEPTION
    perception_result = action_layer.process_user_input_with_perception(user_input)
    
    # STAGE 2: MEMORY
    stored_facts = action_layer.recall_user_facts()
    memory_context = action_layer.get_memory_context()
    
    # STAGE 3: DECISION
    decision_result = action_layer.make_contextual_decision(user_input)
    
    # STAGE 4: ACTION
    result = await action_layer.handle_user_input_action(arguments)
```

### Data Flow

```
User Input
    ↓
PERCEPTION (extract facts)
    ↓
MEMORY (store & retrieve)
    ↓
DECISION (analyze context)
    ↓
ACTION (execute)
    ↓
LLM Response
    ↓
Loop back to PERCEPTION
```

---

## 📚 Teaching Flow

### Phase 1: User Info Collection (Optional)
- Friendly conversation to learn about the user
- Extracts: name, age, interests, learning goals
- All questions optional - user can skip
- Stores facts for personalization

### Phase 2: Introduction
- Ask user what topic they want to learn
- Store topic selection
- Transition to explanation phase

### Phase 3: Explanation
- Break topic into 5 simple steps
- Use examples relevant to user's interests
- Check understanding after each step
- Adjust complexity based on user's age

### Phase 4: Quiz
- Ask 3-4 questions to test understanding
- Provide feedback on answers
- Encourage learning from mistakes

### Phase 5: Report
- Generate comprehensive learning report
- Include: topic covered, progress, strengths, areas for improvement
- Send via email (using MCP email tool)

---

## 🛠️ Technologies

- **Python 3.8+** - Core language
- **Google Gemini 2.0 Flash Exp** - LLM for natural language processing
- **MCP (Model Context Protocol)** - Tool execution framework
- **Pydantic** - Data validation and modeling
- **asyncio** - Asynchronous execution
- **python-dotenv** - Environment variable management
- **JSON** - Data persistence

---

## 🎓 Educational Philosophy

The Teacher Agent follows these principles:

1. **Personalization First** - Every student is unique
2. **Active Learning** - Engage through questions and interaction
3. **Understanding Over Memorization** - Check comprehension frequently
4. **Adaptive Difficulty** - Match student's level
5. **Positive Reinforcement** - Encourage and support
6. **Context-Aware Teaching** - Use relevant examples from student's interests

---

## 🧩 Modular Design

Each module has a single responsibility:

| Module | Responsibility | Cognitive Stage |
|--------|---------------|-----------------|
| `teacher_agent.py` | Main orchestrator | All 4 stages |
| `perception.py` | Fact extraction & analysis | Stage 1 |
| `memory.py` | Fact storage & retrieval | Stage 2 |
| `decision.py` | Context-aware decisions | Stage 3 |
| `action.py` | Helper methods | Stage 4 |

---

## 🤝 Contributing

This is an educational project demonstrating agentic architecture with cognitive stages. Contributions welcome!

---

## 📝 License

[Add your license here]

---

## 👥 Authors

[Add author information]

---

## 🙏 Acknowledgments

- Google Gemini AI for LLM capabilities
- MCP framework for tool orchestration
- TSAI for the educational foundation

---

**Built with 🧠 using 4 Cognitive Stages Architecture**
