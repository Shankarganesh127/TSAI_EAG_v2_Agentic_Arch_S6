# 🧠 Teacher Agent - AI-Powered Interactive Learning System

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![MCP](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-green.svg)](https://modelcontextprotocol.io/)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-orange.svg)](https://ollama.ai/)

An intelligent AI tutor that thinks like a human using **4 Cognitive Stages** - powered by **local Ollama LLM** and **MCP (Model Context Protocol)** for tool execution. The agent perceives student needs, remembers preferences, makes informed decisions, and takes actions to deliver personalized teaching experiences.

---

### 🌟 What Makes It Special?

1. **🔍 PERCEPTION** - LLM-powered fact extraction and perspective understanding from conversations
2. **💾 MEMORY** - Persistent memory system that recalls student preferences across entire sessions
3. **🎯 DECISION** - Two-phase architecture (parse → execute) for reliable function calling
4. **🚀 ACTION** - MCP tool integration for dynamic interactions (input, email, sessions)

### ⚡ Core Capabilities

- **Adaptive Teaching** - Adjusts explanations based on student age, interests, and comprehension
- **Interactive Quizzes** - Exactly 4 questions with immediate feedback and learning reinforcement
- **Comprehensive Reports** - 9-section detailed learning summary with quiz analytics
- **Email Integration** - SMTP delivery of complete learning journey to student inbox
- **Perception System** - Extracts facts from conversations and understands learning perspectives
- **Local LLM** - Runs on local Ollama (gpt-oss:20b) for privacy and full control
- **State Management** - Tracks teaching phases, quiz progress, email collection seamlessly

---

## 📖 Table of Contents

- [🏗️ Architecture](#️-architecture)
- [📁 Project Structure](#-project-structure)
- [🚀 Installation](#-installation)
- [⚙️ Configuration](#️-configuration)
- [📚 Usage](#-usage)
- [🎓 Teaching Flow](#-teaching-flow)
- [📧 Email Report Structure](#-email-report-structure)
- [🔧 Technologies](#-technologies)
- [🧩 API Documentation](#-api-documentation)
- [🐛 Troubleshooting](#-troubleshooting)
- [🤝 Contributing](#-contributing)

---

## 🏗️ Architecture

### System Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                     teacher_agent.py                               │
│                   (Main Orchestrator - 917 lines)                  │
│                                                                    │
│  🔄 Orchestrates the 4 COGNITIVE STAGES in continuous loop:       │
│                                                                    │
│  1️⃣  PERCEPTION → Extract facts & understand user perspective      │
│  2️⃣  MEMORY     → Store/recall user information across session    │
│  3️⃣  DECISION   → Parse LLM response & make teaching decisions    │
│  4️⃣  ACTION     → Execute MCP tools & manage interactions         │
│                                                                    │
│  Global State Variables:                                          │
│  • teaching_phase (introduction/explanation/quiz/report)          │
│  • quiz_question_count (limits to exactly 4 questions)            │
│  • user_email (tracks email collection state)                     │
│  • user_memory (persistent fact storage)                          │
│  • perception_context (extracted insights)                        │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
                                  ↓
        ┌─────────────────────────┼─────────────────────────┐
        ↓                         ↓                         ↓
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  perception.py   │    │    memory.py     │    │   decision.py    │
│   (132 lines)    │    │                  │    │   (207+ lines)   │
├──────────────────┤    ├──────────────────┤    ├──────────────────┤
│ PerceptionSchema │    │ memory class     │    │ parse_function_  │
│                  │    │                  │    │ call()           │
│ extract_facts_   │    │ store_fact()     │    │                  │
│ from_input()     │    │ recall_all()     │    │ Handles:         │
│                  │    │ get_context()    │    │ • FUNCTION_CALL  │
│ understand_user_ │    │                  │    │ • JSON format    │
│ perspective()    │    │ Persistent       │    │ • Plain text     │
│                  │    │ storage with     │    │                  │
│ percept()        │    │ list of dicts    │    │ Returns:         │
│                  │    │                  │    │ • is_function_   │
│ Receives:        │    │                  │    │   call           │
│ • user_inputs    │    │                  │    │ • func_name      │
│ • llm_prompt     │    │                  │    │ • raw_params     │
│ • llm_response   │    │                  │    │ • function_info  │
│ • user_memory    │    │                  │    │                  │
└──────────────────┘    └──────────────────┘    └──────────────────┘
                                                           ↓
                                              ┌──────────────────────┐
                                              │    action.py         │
                                              │   (725 lines)        │
                                              ├──────────────────────┤
                                              │ execute_tool_with_   │
                                              │ parsed_decision()    │
                                              │                      │
                                              │ Executes MCP tools:  │
                                              │ • get_user_input     │
                                              │ • send_report_email  │
                                              │ • exit_session       │
                                              │                      │
                                              │ Special handlers:    │
                                              │ • _parse_send_report│
                                              │   _email_args()      │
                                              │ • _parse_standard_   │
                                              │   args()             │
                                              │                      │
                                              │ Type conversion      │
                                              │ Error handling       │
                                              └──────────────────────┘
                                                           ↓
                                              ┌──────────────────────┐
                                              │ teacher_mcp_server.py│
                                              │   (262 lines)        │
                                              ├──────────────────────┤
                                              │ MCP Server with:     │
                                              │ • stdio transport    │
                                              │ • Tool definitions   │
                                              │ • SMTP integration   │
                                              │                      │
                                              │ Tools:               │
                                              │ • get_user_input     │
                                              │ • send_report_email  │
                                              │ • exit_session       │
                                              │ • get_email_status   │
                                              │                      │
                                              │ Gmail Integration:   │
                                              │ smtp.gmail.com:587   │
                                              │ TLS encryption       │
                                              └──────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│                         prompting.py                               │
│                                                                    │
│  🤖 Local Ollama LLM Integration                                   │
│  • Model: gpt-oss:20b                                             │
│  • OpenAI-compatible API (http://localhost:8080)                  │
│  • Supports function calling                                      │
│  • Configurable: temperature, max_tokens, etc.                    │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

### Two-Phase Decision Architecture

The system implements a **two-phase architecture** for robust and reliable function calling:

#### **Phase 1: DECISION (Parse)**
- **File**: `decision.py`
- **Function**: `parse_function_call(response_text)`
- **Purpose**: Identifies and extracts function calls from LLM responses
- **Handles**:
  - `FUNCTION_CALL: function_name(param1="value1", param2="value2")` format
  - Pure JSON format `{"function": "name", "arguments": {...}}`
  - Embedded JSON in text responses
- **Returns**:
  ```python
  {
      "is_function_call": True/False,
      "func_name": "function_name",
      "raw_params": "extracted_params_string",
      "function_info": {
          "function": "function_name",
          "arguments": {"param1": "value1", ...}
      }
  }
  ```

#### **Phase 2: ACTION (Execute)**
- **File**: `action.py`
- **Function**: `execute_tool_with_parsed_decision(session, tools, decision_result)`
- **Purpose**: Executes MCP tools based on parsed decisions
- **Process**:
  1. Receives parsed decision from Phase 1
  2. Matches function name to available MCP tools
  3. Validates parameters against tool schema
  4. Performs type conversion (str → int, bool, etc.)
  5. Executes tool via MCP session
  6. Handles errors and returns results
- **Special Handlers**:
  - `_parse_send_report_email_args()` - Custom email parameter handling
  - `_parse_standard_args()` - Standard argument parsing with type conversion

**Benefits**:
- ✅ **Separation of Concerns** - Parsing logic separate from execution
- ✅ **Reliable** - Multiple format support with fallback handling
- ✅ **Maintainable** - Easy to update parsing without affecting execution
- ✅ **Debuggable** - Clear visibility into parse vs execute failures

### Data Flow

```
User Input
    ↓
┌─────────────────────────────────┐
│ STAGE 1: PERCEPTION             │
│ • Extract facts from input      │
│ • Understand user perspective   │
│ • Include LLM context           │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│ STAGE 2: MEMORY                 │
│ • Store extracted facts         │
│ • Retrieve relevant facts       │
│ • Build memory context          │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│ STAGE 3: DECISION               │
│ • Enrich prompt with context    │
│ • Send to LLM (Ollama)          │
│ • Parse LLM response            │
│ • Identify function calls       │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│ STAGE 4: ACTION                 │
│ • Execute MCP tools             │
│ • Get user input                │
│ • Send emails                   │
│ • Manage session state          │
└─────────────────────────────────┘
    ↓
Loop back to STAGE 1 (PERCEPTION)
```

---

## 📁 Project Structure

```
EAG_v2_Agentic_Arch_S6/
├── teacher_agent.py          # 🎯 Main orchestrator (917 lines)
│                            #    - System prompt with 9-section email structure
│                            #    - Global state management
│                            #    - 4-stage cognitive loop
│                            #    - Teaching phase transitions
│
├── perception.py             # 🔍 LLM-based fact extraction (132 lines)
│                            #    - PerceptionSchema class
│                            #    - extract_facts_from_input()
│                            #    - understand_user_perspective()
│                            #    - percept() - main entry point
│
├── memory.py                 # 💾 Fact storage and retrieval
│                            #    - memory class
│                            #    - store_fact(), recall_all()
│                            #    - get_context() for prompts
│
├── decision.py               # 🎯 Function call parsing (207+ lines)
│                            #    - parse_function_call()
│                            #    - Handles multiple formats
│                            #    - Returns structured decision
│
├── action.py                 # 🚀 MCP tool execution (725 lines)
│                            #    - execute_tool_with_parsed_decision()
│                            #    - _parse_send_report_email_args()
│                            #    - _parse_standard_args()
│                            #    - Type conversion and validation
│
├── teacher_mcp_server.py     # 🔌 MCP server (262 lines)
│                            #    - MCP tool definitions
│                            #    - SMTP email integration
│                            #    - get_user_input, send_report_email
│                            #    - exit_session, get_email_status
│
├── prompting.py              # 🤖 Ollama LLM integration
│                            #    - OpenAI-compatible client
│                            #    - Function calling support
│                            #    - Model: gpt-oss:20b
│
├── main.py                   # 🚀 Alternative entry point
├── pyproject.toml            # 📦 Project dependencies (uv package manager)
├── .env                      # 🔑 Environment variables
│                            #    - LOCAL_HOST, API_KEY, MODEL
│                            #    - SMTP credentials
│
└── README.md                 # 📖 This file
```

---

## 🚀 Installation

### Prerequisites

- **Python 3.13+** (tested with Python 3.13.7)
- **UV package manager** (recommended) or pip
- **Ollama** running locally with gpt-oss:20b model
- **Gmail account** with app password for email reports

### Step 1: Install Ollama

```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Windows
# Download from https://ollama.ai/download
```

### Step 2: Pull the LLM Model

```bash
# Start Ollama server
ollama serve

# Pull the model (in a new terminal)
ollama pull gpt-oss:20b
```

### Step 3: Clone the Repository

```bash
git clone <repository-url>
cd EAG_v2_Agentic_Arch_S6
```

### Step 4: Install Python Dependencies

```bash
# Using UV (recommended)
pip install uv
uv pip install -e .

# Or using pip
pip install -e .
```

**Key Dependencies:**
- `openai` - For Ollama API client
- `python-dotenv` - Environment variable management
- `mcp` - Model Context Protocol
- Perception/Memory/Decision/Action modules (included)

### Step 5: Set Up Gmail App Password

1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable 2-Step Verification
3. Go to "App passwords"
4. Generate a new app password for "Mail"
5. Copy the 16-character password

---

## ⚙️ Configuration

Create a `.env` file in the project root:

```env
# Ollama LLM Configuration
LOCAL_HOST=http://localhost:8080/v1
LOCAL_OLLAMA_API_KEY=ollama
MODEL=gpt-oss:20b

# SMTP Email Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-16-char-app-password

# System Configuration
MAX_ITERATIONS=30
```

### Configuration Details

| Variable | Description | Example |
|----------|-------------|---------|
| `LOCAL_HOST` | Ollama API endpoint | `http://localhost:8080/v1` |
| `LOCAL_OLLAMA_API_KEY` | API key (usually "ollama") | `ollama` |
| `MODEL` | Ollama model name | `gpt-oss:20b` |
| `SMTP_HOST` | SMTP server address | `smtp.gmail.com` |
| `SMTP_PORT` | SMTP port (TLS) | `587` |
| `SMTP_USER` | Your Gmail address | `you@gmail.com` |
| `SMTP_PASS` | Gmail app password | `abcd efgh ijkl mnop` |
| `MAX_ITERATIONS` | Max conversation loops | `30` |

### Verifying Ollama Setup

```bash
# Check if Ollama is running
curl http://localhost:8080/v1/models

# Test the model
ollama run gpt-oss:20b "Hello, how are you?"
```

---

## 📚 Usage

### Running the Teacher Agent

```bash
# Make sure Ollama is running
ollama serve

# In a new terminal, run the teacher agent
python teacher_agent.py
```

### Example Session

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

──────────────────────────────────────────────────────────
🔄 ITERATION 1
──────────────────────────────────────────────────────────

Hello! I'm your AI tutor. What topic would you like to learn today?
> I want to learn about photosynthesis

✅ Great choice! Let's explore photosynthesis together...

──────────────────────────────────────────────────────────
🔄 ITERATION 2
──────────────────────────────────────────────────────────

🔍 PERCEPTION
   📝 Extracted facts:
      1. Topic: photosynthesis
      2. User shows interest in biology

💾 MEMORY
   📚 Total facts stored: 2

🎯 DECISION
   → Teaching phase: explanation
   → Starting step-by-step explanation

🚀 ACTION
   → Explaining photosynthesis step 1...

[Teaching continues for 5 steps]

──────────────────────────────────────────────────────────
🔄 QUIZ PHASE
──────────────────────────────────────────────────────────

Question 1/4: What is the main purpose of photosynthesis?
> To produce food for plants

✅ Correct! Great job...

[3 more questions]

──────────────────────────────────────────────────────────
📧 REPORT PHASE
──────────────────────────────────────────────────────────

What email address should I send your learning report to?
> student@example.com

📧 Email captured: student@example.com
📧 Report email sent successfully!

Thank you for learning with Teacher Agent!
```

### Command Line Options

```bash
# Standard run
python teacher_agent.py

# With debug output (if implemented)
python teacher_agent.py --debug

# Using alternative entry point
python main.py
```

---

## 🎓 Teaching Flow

The Teacher Agent guides students through a structured 5-phase learning journey:

### Phase 1: Introduction
**Goal**: Select learning topic

```
Teacher: "Hello! What would you like to learn today?"
Student: "I want to learn about gravity"
         ↓
System extracts: topic = "gravity"
         ↓
Phase transition → Explanation
```

### Phase 2: Explanation
**Goal**: Teach in 5 simple steps with comprehension checks

```
Step 1: Introduction to concept
   ↓
Check understanding
   ↓
Step 2: Core mechanism
   ↓
Check understanding
   ↓
Step 3: Examples
   ↓
Check understanding
   ↓
Step 4: Applications
   ↓
Check understanding
   ↓
Step 5: Summary
   ↓
Phase transition → Quiz
```

**Key Features**:
- Adapts to student age and interests
- Uses relevant examples from student preferences
- Checks understanding after each step
- Adjusts complexity based on responses

### Phase 3: Quiz
**Goal**: Test comprehension with exactly 4 questions

```
Question 1/4: [Question based on Step 1-2]
Student answers → Feedback

Question 2/4: [Question based on Step 3]
Student answers → Feedback

Question 3/4: [Question based on Step 4]
Student answers → Feedback

Question 4/4: [Question based on Step 5]
Student answers → Feedback
         ↓
quiz_question_count reaches 4
         ↓
Phase transition → Report
```

**Implementation**:
```python
# In teacher_agent.py
quiz_question_count = 0  # Global tracker

# After each quiz question
if teaching_phase == "quiz":
    quiz_question_count += 1
    if quiz_question_count >= 4:
        teaching_phase = "report"
        # Auto-transition to email report
```

### Phase 4: Report (Two-Step Process)

#### Step 1: Email Collection
```python
# System checks if email is collected
if user_email is None:
    prompt = "What email address should I send your report to?"
    # Wait for user response
    if '@' in user_response:
        user_email = user_response
        # Proceed to Step 2
```

#### Step 2: Generate & Send Report
```python
# System generates comprehensive 9-section report
report = generate_comprehensive_report()

# Sends via MCP send_report_email tool
send_report_email(
    to=user_email,
    report_type="Final Learning Report",
    report_content=report,
    subject=f"Your {topic} Learning Report"
)

# Immediately exit after sending
teaching_phase = "completed"
break  # Exit main loop
```

**State Management**:
```python
# Global variable prevents loop
user_email = None  # Initially

# After collection
user_email = "student@example.com"  # Stored

# Next iteration checks
if user_email is None:
    # Ask for email
else:
    # Send report and exit
```

### Phase 5: Session Complete

```
📧 Report email sent successfully!
Thank you for learning with Teacher Agent!

[Session ends]
```

---

## 📧 Email Report Structure

The Teacher Agent generates comprehensive 9-section learning reports sent to students via email:

### Report Format

```
Subject: Your [Topic] Learning Report - Teacher Agent

───────────────────────────────────────────────────
🎓 YOUR LEARNING REPORT
───────────────────────────────────────────────────

1️⃣ WARM GREETING & CONGRATULATIONS
   Hello [Student Name],
   
   Congratulations on completing your learning journey 
   on [Topic]! I'm so proud of your dedication...

2️⃣ TOPIC SUMMARY
   Today we explored: [Topic Name]
   
   We covered the following key concepts:
   • [Concept 1]
   • [Concept 2]
   • [Concept 3]
   ...

3️⃣ LEARNING HIGHLIGHTS
   Throughout our session, we discussed:
   
   Step 1: [Step 1 explanation summary]
   Step 2: [Step 2 explanation summary]
   Step 3: [Step 3 explanation summary]
   Step 4: [Step 4 explanation summary]
   Step 5: [Step 5 explanation summary]

4️⃣ QUIZ RESULTS (Detailed)
   
   Question 1: [Full question text]
   Your Answer: [Student's answer]
   Correct Answer: [Correct answer]
   Result: ✅ Correct / ❌ Incorrect
   
   Question 2: [Full question text]
   Your Answer: [Student's answer]
   Correct Answer: [Correct answer]
   Result: ✅ Correct / ❌ Incorrect
   
   Question 3: [Full question text]
   Your Answer: [Student's answer]
   Correct Answer: [Correct answer]
   Result: ✅ Correct / ❌ Incorrect
   
   Question 4: [Full question text]
   Your Answer: [Student's answer]
   Correct Answer: [Correct answer]
   Result: ✅ Correct / ❌ Incorrect

5️⃣ SCORE SUMMARY
   You answered 3 out of 4 questions correctly!
   Score: 75%
   
   Grade: Good Job! / Excellent! / Keep Practicing!

6️⃣ AREAS OF STRENGTH
   You demonstrated strong understanding of:
   • [Strength 1 - based on correct answers]
   • [Strength 2 - based on correct answers]
   ...

7️⃣ SUGGESTIONS FOR IMPROVEMENT
   To deepen your understanding, consider reviewing:
   • [Area 1 - based on incorrect answers]
   • [Area 2 - based on incorrect answers]
   ...
   
   Recommended resources:
   - [Resource 1]
   - [Resource 2]

8️⃣ NEXT STEPS & ENCOURAGEMENT
   Keep up the great work! Here's what you can do next:
   
   1. Practice the concepts we covered today
   2. Explore [Related Topic 1]
   3. Try [Suggested Activity]
   
   Remember: Learning is a journey, not a destination!

9️⃣ WARM CLOSING
   Thank you for learning with me today! I'm here 
   whenever you're ready for your next learning adventure.
   
   Keep being curious and keep asking questions!
   
   Best regards,
   Your AI Tutor - Teacher Agent

───────────────────────────────────────────────────
```

### Implementation Details

The email report is generated in `teacher_agent.py` system prompt:

```python
# In teacher_agent.py lines 133-283
COMPREHENSIVE_REPORT_STRUCTURE = """
When generating the final learning report, include ALL of the following:

1. Warm Greeting & Congratulations
2. Topic Summary
3. Learning Highlights (all 5 explanation steps)
4. Quiz Results (ALL questions with student answers and correct answers)
5. Score Summary (X/4, percentage, grade)
6. Areas of Strength
7. Suggestions for Improvement
8. Next Steps & Encouragement
9. Warm Closing

CRITICAL: Include ALL quiz questions, student answers, 
and correct answers in section 4.
"""
```

### Email Sending Process

```python
# Phase 1: Collect email
if user_email is None:
    ask_for_email()

# Phase 2: Generate and send
else:
    report = generate_comprehensive_report()
    
    send_report_email(
        to=user_email,
        report_type="Final Learning Report",
        report_content=report,
        subject=f"Your {current_topic} Learning Report"
    )
    
    # Exit immediately after sending
    teaching_phase = "completed"
    break
```

### SMTP Configuration (teacher_mcp_server.py)

```python
# Lines 150-200
def send_report_email(to, report_type, report_content, subject, cc=None, bcc=None):
    # Load SMTP configuration from .env
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    
    # Create email message
    msg = MIMEMultipart()
    msg['From'] = smtp_user
    msg['To'] = to
    msg['Subject'] = subject
    
    # Attach report content
    msg.attach(MIMEText(report_content, 'plain'))
    
    # Send via SMTP
    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
```

**Benefits**:
- ✅ **Comprehensive** - Captures entire learning journey
- ✅ **Personalized** - Includes student-specific feedback
- ✅ **Actionable** - Provides next steps and resources
- ✅ **Professional** - Well-formatted and encouraging
- ✅ **Reliable** - Single send with immediate session exit

---

## 🔧 Technologies

### Core Technologies

| Technology | Version | Purpose |
|------------|---------|---------|
| **Python** | 3.13.7 | Core programming language |
| **Ollama** | Latest | Local LLM inference engine |
| **MCP** | Latest | Model Context Protocol for tool calling |
| **UV** | Latest | Fast Python package manager |

### Python Packages

| Package | Purpose |
|---------|---------|
| `openai` | OpenAI-compatible API client for Ollama |
| `python-dotenv` | Environment variable management |
| `mcp` | Model Context Protocol SDK |
| `smtplib` | SMTP email sending (built-in) |
| `email.mime` | Email message formatting (built-in) |
| `asyncio` | Asynchronous execution (built-in) |
| `json` | JSON parsing and generation (built-in) |
| `re` | Regular expressions for parsing (built-in) |

### LLM Model

- **Name**: gpt-oss:20b
- **Type**: Open-source GPT-style model
- **Parameters**: 20 billion
- **Context Length**: Configurable
- **Function Calling**: Supported
- **Deployment**: Local Ollama server

### MCP Tools

```python
# Defined in teacher_mcp_server.py
tools = [
    {
        "name": "get_user_input",
        "description": "Get input from the user",
        "input_schema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string"}
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "send_report_email",
        "description": "Send learning report via email",
        "input_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "report_type": {"type": "string"},
                "report_content": {"type": "string"},
                "subject": {"type": "string"},
                "cc": {"type": "string"},
                "bcc": {"type": "string"}
            },
            "required": ["to", "report_type", "report_content", "subject"]
        }
    },
    {
        "name": "exit_session",
        "description": "End the teaching session",
        "input_schema": {
            "type": "object",
            "properties": {
                "reason": {"type": "string"}
            },
            "required": ["reason"]
        }
    }
]
```

### Architecture Patterns

- **Cognitive Architecture** - 4-stage processing (Perception → Memory → Decision → Action)
- **Two-Phase Execution** - Separation of parsing and execution
- **State Management** - Global variables for session state
- **Async/Await** - Non-blocking I/O operations
- **MCP Protocol** - Standardized tool calling interface
- **LLM Function Calling** - Structured function invocation from natural language

---

## 🧩 API Documentation

### Perception Module (`perception.py`)

#### `PerceptionSchema`

Main class for extracting facts and understanding user perspective.

```python
class PerceptionSchema:
    def __init__(self, user_inputs: str, llm_prompt: str, llm_response: str, user_memory):
        """
        Initialize perception with full conversation context.
        
        Args:
            user_inputs: Latest user input text
            llm_prompt: The prompt sent to LLM
            llm_response: The response from LLM
            user_memory: memory object containing stored facts
        """
```

#### `extract_facts_from_input()`

```python
async def extract_facts_from_input(self) -> str:
    """
    Extract meaningful facts from user input using LLM.
    
    Returns:
        str: Extracted facts (comma-separated or descriptive text)
    
    Example:
        Input: "I'm 12 and love space"
        Output: "Age: 12 years old, Interest: space, Enthusiasm: high"
    """
```

#### `understand_user_perspective()`

```python
async def understand_user_perspective(self, extracted_facts: str) -> str:
    """
    Analyze user's learning style and perspective.
    
    Args:
        extracted_facts: Facts extracted from input
    
    Returns:
        str: User perspective analysis
    
    Example:
        Output: "User shows strong interest in STEM topics. 
                 Teaching should use space-related examples."
    """
```

#### `percept()`

```python
async def percept(self) -> dict:
    """
    Main entry point for perception stage.
    
    Returns:
        dict: {
            "extracted_facts": str,
            "user_perspective": str,
            "total_facts_in_memory": int
        }
    
    Process:
        1. Extract facts from user input
        2. Store facts in memory
        3. Understand user perspective
        4. Return comprehensive result
    """
```

---

### Memory Module (`memory.py`)

#### `memory`

Class for persistent fact storage and retrieval.

```python
class memory:
    def __init__(self):
        """Initialize memory with empty fact list."""
        self.facts = []
```

#### `store_fact()`

```python
def store_fact(self, fact: str):
    """
    Store a new fact in memory.
    
    Args:
        fact: Fact string to store
    
    Example:
        memory.store_fact("Age: 12 years old")
        memory.store_fact("Interest: space")
    """
```

#### `recall_all()`

```python
def recall_all(self) -> list:
    """
    Retrieve all stored facts.
    
    Returns:
        list: All stored facts
    
    Example:
        ["Age: 12 years old", "Interest: space", "Topic: gravity"]
    """
```

#### `get_context()`

```python
def get_context(self) -> str:
    """
    Get memory context as formatted string for LLM prompts.
    
    Returns:
        str: Formatted fact list or empty message
    
    Example:
        "1. Age: 12 years old\\n2. Interest: space\\n3. Topic: gravity"
    """
```

---

### Decision Module (`decision.py`)

#### `parse_function_call()`

```python
def parse_function_call(response_text: str) -> dict:
    """
    Parse LLM response to identify and extract function calls.
    
    Args:
        response_text: Raw LLM response text
    
    Returns:
        dict: {
            "is_function_call": bool,
            "func_name": str | None,
            "raw_params": str | None,
            "function_info": dict | None
        }
    
    Supported Formats:
        1. FUNCTION_CALL: get_user_input(prompt="Hello")
        2. {"function": "get_user_input", "arguments": {"prompt": "Hello"}}
        3. JSON embedded in text
    
    Example:
        Input: "FUNCTION_CALL: get_user_input(prompt=\\"What topic?\\")"
        Output: {
            "is_function_call": True,
            "func_name": "get_user_input",
            "raw_params": 'prompt="What topic?"',
            "function_info": {
                "function": "get_user_input",
                "arguments": {"prompt": "What topic?"}
            }
        }
    """
```

---

### Action Module (`action.py`)

#### `execute_tool_with_parsed_decision()`

```python
async def execute_tool_with_parsed_decision(
    session: ClientSession,
    tools: list,
    decision_result: dict
) -> dict:
    """
    Execute MCP tool based on parsed decision from decision.py.
    
    Args:
        session: MCP client session
        tools: List of available MCP tools
        decision_result: Parsed decision from parse_function_call()
    
    Returns:
        dict: {
            "success": bool,
            "result": Any,
            "error": str | None
        }
    
    Process:
        1. Extract function name and arguments
        2. Find matching MCP tool
        3. Validate parameters against schema
        4. Perform type conversion
        5. Execute tool via MCP
        6. Return result
    
    Example:
        decision_result = {
            "is_function_call": True,
            "func_name": "get_user_input",
            "function_info": {
                "function": "get_user_input",
                "arguments": {"prompt": "What topic?"}
            }
        }
        
        result = await execute_tool_with_parsed_decision(
            session, tools, decision_result
        )
        # Returns: {"success": True, "result": {"content": [...]}}
    """
```

#### `_parse_send_report_email_args()`

```python
def _parse_send_report_email_args(function_info: dict) -> dict:
    """
    Special handler for send_report_email arguments.
    
    Args:
        function_info: Function info with arguments
    
    Returns:
        dict: Properly formatted email arguments
    
    Handles:
        - Optional cc and bcc fields
        - String conversion for all fields
        - Default values
    """
```

#### `_parse_standard_args()`

```python
def _parse_standard_args(function_info: dict, input_schema: dict) -> dict:
    """
    Standard argument parser with type conversion.
    
    Args:
        function_info: Function info with arguments
        input_schema: MCP tool input schema
    
    Returns:
        dict: Type-converted arguments
    
    Handles:
        - String → int conversion
        - String → bool conversion
        - Required vs optional fields
        - Type validation
    
    Example:
        input_schema = {
            "properties": {
                "count": {"type": "integer"},
                "enabled": {"type": "boolean"}
            }
        }
        
        function_info = {
            "arguments": {"count": "5", "enabled": "true"}
        }
        
        result = _parse_standard_args(function_info, input_schema)
        # Returns: {"count": 5, "enabled": True}
    """
```

---

### Prompting Module (`prompting.py`)

#### LLM Client

```python
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("LOCAL_HOST", "http://localhost:8080/v1"),
    api_key=os.getenv("LOCAL_OLLAMA_API_KEY", "ollama")
)

def get_llm_response(
    prompt: str,
    model: str = "gpt-oss:20b",
    temperature: float = 0.7,
    max_tokens: int = 2000
) -> str:
    """
    Get response from local Ollama LLM.
    
    Args:
        prompt: Input prompt
        model: Model name
        temperature: Randomness (0.0-1.0)
        max_tokens: Max response length
    
    Returns:
        str: LLM response text
    """
```

---

### MCP Server (`teacher_mcp_server.py`)

#### Tool: `get_user_input`

```python
@server.call_tool()
async def get_user_input(arguments: dict) -> list[TextContent]:
    """
    Get input from user via command line.
    
    Arguments:
        prompt (str): Question/prompt to display
    
    Returns:
        list[TextContent]: User's response
    
    Example:
        get_user_input(prompt="What topic?")
        # Returns: [TextContent(text="I want to learn gravity")]
    """
```

#### Tool: `send_report_email`

```python
@server.call_tool()
async def send_report_email(arguments: dict) -> list[TextContent]:
    """
    Send learning report via SMTP email.
    
    Arguments:
        to (str): Recipient email address
        report_type (str): Type of report
        report_content (str): Full report text
        subject (str): Email subject line
        cc (str, optional): CC recipients
        bcc (str, optional): BCC recipients
    
    Returns:
        list[TextContent]: Success/failure message
    
    Process:
        1. Load SMTP credentials from .env
        2. Create MIME email message
        3. Attach report content
        4. Send via SMTP with TLS
    
    Example:
        send_report_email(
            to="student@example.com",
            report_type="Final Learning Report",
            report_content="...",
            subject="Your Gravity Learning Report"
        )
    """
```

#### Tool: `exit_session`

```python
@server.call_tool()
async def exit_session(arguments: dict) -> list[TextContent]:
    """
    End the teaching session.
    
    Arguments:
        reason (str): Reason for ending session
    
    Returns:
        list[TextContent]: Exit confirmation message
    
    Example:
        exit_session(reason="Learning complete")
    """
```

---

## 🐛 Troubleshooting

### Common Issues and Solutions

#### 1. Ollama Connection Error

**Error**:
```
Connection refused to http://localhost:8080
```

**Solution**:
```bash
# Check if Ollama is running
ps aux | grep ollama

# If not running, start it
ollama serve

# Verify it's accessible
curl http://localhost:8080/v1/models
```

**Alternative**: Update `.env` if Ollama runs on different port:
```env
LOCAL_HOST=http://localhost:11434/v1
```

---

#### 2. Model Not Found

**Error**:
```
Model gpt-oss:20b not found
```

**Solution**:
```bash
# Pull the model
ollama pull gpt-oss:20b

# Verify installation
ollama list

# Test the model
ollama run gpt-oss:20b "Test"
```

---

#### 3. Email Sending Fails

**Error**:
```
SMTPAuthenticationError: Username and Password not accepted
```

**Solutions**:

**A. Generate Gmail App Password**:
1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable 2-Step Verification
3. Search for "App passwords"
4. Generate password for "Mail"
5. Update `.env`:
```env
SMTP_PASS=abcd efgh ijkl mnop
```

**B. Check SMTP Settings**:
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-full-email@gmail.com
```

**C. Test SMTP Manually**:
```python
import smtplib
from email.mime.text import MIMEText

msg = MIMEText("Test")
msg['Subject'] = 'Test'
msg['From'] = 'your@gmail.com'
msg['To'] = 'test@example.com'

with smtplib.SMTP('smtp.gmail.com', 587) as server:
    server.starttls()
    server.login('your@gmail.com', 'your-app-password')
    server.send_message(msg)
print("✅ Email sent successfully!")
```

---

#### 4. Quiz Loop Never Ends

**Symptom**: Quiz keeps asking questions beyond 4

**Check**:
```python
# In teacher_agent.py, verify this logic exists
if teaching_phase == "quiz":
    quiz_question_count += 1
    print(f"Quiz question count: {quiz_question_count}")
    
    if quiz_question_count >= 4:
        print("Transitioning to report phase...")
        teaching_phase = "report"
```

**Solution**: Already fixed in current version (lines 610-628)

---

#### 5. Email Collection Loop

**Symptom**: After entering email, system asks for email again

**Check**:
```python
# Verify user_email is set correctly
if '@' in user_response and user_email is None:
    user_email = user_response
    print(f"📧 Email captured: {user_email}")
```

**Solution**: Already fixed with `user_email` state tracking (lines 620-628)

---

#### 6. Multiple Emails Sent

**Symptom**: Receives 2-3 copies of the same report

**Check**:
```python
# Verify break statement exists after email send
if func_name == "send_report_email":
    print("\n📧 Report email sent successfully!")
    teaching_phase = "completed"
    break  # ← Must exit immediately
```

**Solution**: Already fixed with immediate break (lines 637-643)

---

#### 7. Function Call Not Recognized

**Error**: LLM response doesn't trigger tool execution

**Debug**:
```python
# Add debug output in decision.py
decision_result = parse_function_call(response_text)
print(f"Debug - is_function_call: {decision_result['is_function_call']}")
print(f"Debug - func_name: {decision_result['func_name']}")
print(f"Debug - raw response: {response_text[:200]}")
```

**Common Causes**:
- LLM not including "FUNCTION_CALL:" prefix
- Malformed JSON in response
- Missing function format in system prompt

**Solution**: System prompt includes clear format instructions (lines 330-345)

---

#### 8. MCP Server Won't Start

**Error**:
```
Failed to start MCP server
```

**Solution**:
```bash
# Check if port is already in use
lsof -i :8080  # macOS/Linux
netstat -ano | findstr :8080  # Windows

# Kill existing process if needed
kill -9 <PID>  # macOS/Linux
taskkill /PID <PID> /F  # Windows

# Restart MCP server
python teacher_mcp_server.py
```

---

#### 9. Perception Not Extracting Facts

**Symptom**: Memory shows 0 facts after user input

**Debug**:
```python
# In teacher_agent.py, add debug output
perception_result = await perception.percept()
print(f"Debug - Extracted facts: {perception_result['extracted_facts']}")
print(f"Debug - Facts in memory: {perception_result['total_facts_in_memory']}")
```

**Common Causes**:
- LLM not responding to fact extraction prompt
- Perception not receiving user input correctly
- Memory not storing facts

**Solution**: Verify perception receives full context (lines 391-449)

---

#### 10. Environment Variables Not Loading

**Error**:
```
KeyError: 'LOCAL_OLLAMA_API_KEY'
```

**Solution**:
```python
# Verify .env file exists
ls -la .env

# Check .env content
cat .env

# Test loading manually
from dotenv import load_dotenv
import os
load_dotenv()
print(os.getenv("LOCAL_OLLAMA_API_KEY"))
```

**Alternative**: Set environment variables manually:
```bash
# macOS/Linux
export LOCAL_OLLAMA_API_KEY=ollama

# Windows PowerShell
$env:LOCAL_OLLAMA_API_KEY="ollama"
```

---

### Performance Tips

1. **Reduce Max Iterations**:
```env
MAX_ITERATIONS=20  # Default: 30
```

2. **Adjust LLM Temperature**:
```python
# In prompting.py
temperature=0.5  # Lower = more focused, Higher = more creative
```

3. **Optimize Model Context**:
```python
# In prompting.py
max_tokens=1500  # Reduce if responses too long
```

4. **Use Smaller Model**:
```bash
# If gpt-oss:20b is slow
ollama pull gpt-oss:7b

# Update .env
MODEL=gpt-oss:7b
```

---

### Debug Mode

Add debug output to track execution:

```python
# In teacher_agent.py main loop
DEBUG = True  # Enable debug output

if DEBUG:
    print(f"[DEBUG] Iteration: {iteration}")
    print(f"[DEBUG] Phase: {teaching_phase}")
    print(f"[DEBUG] Quiz count: {quiz_question_count}")
    print(f"[DEBUG] User email: {user_email}")
    print(f"[DEBUG] Memory facts: {len(user_memory.recall_all())}")
```

---

### Getting Help

If issues persist:

1. **Check logs**: Review console output for error messages
2. **Test components**: Run individual modules to isolate issues
3. **Verify configuration**: Double-check `.env` file
4. **Update dependencies**: `uv pip install --upgrade -e .`
5. **Check Ollama**: Ensure Ollama is running and model is loaded
6. **Test SMTP**: Verify email credentials with standalone test
7. **Review code**: Check recent changes in `teacher_agent.py`

---

## 🤝 Contributing

### Development Setup

```bash
# Clone repository
git clone <repository-url>
cd EAG_v2_Agentic_Arch_S6

# Create virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate  # Windows

# Install in editable mode
uv pip install -e .

# Install dev dependencies (if added)
uv pip install -e ".[dev]"
```

### Code Structure Guidelines

1. **Maintain 4-Stage Architecture**: Keep perception, memory, decision, action separate
2. **Document Functions**: Add docstrings to all functions
3. **Type Hints**: Use type hints for function parameters
4. **Error Handling**: Add try-except blocks for external calls
5. **Debug Output**: Include debug prints for troubleshooting

### Testing Changes

```bash
# Test perception module
python -c "from perception import PerceptionSchema; print('✅ Perception OK')"

# Test memory module
python -c "from memory import memory; m = memory(); m.store_fact('test'); print('✅ Memory OK')"

# Test decision module
python -c "from decision import parse_function_call; print('✅ Decision OK')"

# Test action module
python -c "from action import execute_tool_with_parsed_decision; print('✅ Action OK')"

# Run full system
python teacher_agent.py
```

### Pull Request Guidelines

1. **Describe changes**: Clear description of what and why
2. **Test thoroughly**: Verify all 5 teaching phases work
3. **Update README**: Document new features or changes
4. **Follow style**: Match existing code style and patterns
5. **No breaking changes**: Maintain backward compatibility

---

## 📝 License

MIT License

Copyright (c) 2024 Teacher Agent Project

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## 🙏 Acknowledgments

- **Ollama Team** - For providing excellent local LLM infrastructure
- **MCP Community** - For the Model Context Protocol standard
- **Open Source Contributors** - For the gpt-oss model
- **Google AI** - For inspiration from Gemini API patterns

---

## 📞 Contact & Support

For questions, issues, or contributions:

- **GitHub Issues**: [Create an issue](https://github.com/your-repo/issues)
- **Documentation**: This README
- **Email**: [Your contact email]

---

**Built with ❤️ for education and learning**

*Last updated: 2024*
