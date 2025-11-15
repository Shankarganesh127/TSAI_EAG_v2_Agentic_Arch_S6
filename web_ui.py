"""
===============================================================================
                        🌐 WEB UI FOR TEACHER AGENT
===============================================================================

Simple web interface that acts as a bridge between the user and teacher_agent.py:
- Captures user inputs from web browser
- Sends inputs to teacher_agent.py via a queue
- Displays LLM responses from teacher_agent.py back to the browser

This is purely a UI layer - all logic remains in teacher_agent.py
===============================================================================
"""

import asyncio
import threading
import queue
import io
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import logging
import sys
from datetime import datetime

# Configure logging with UTF-8 encoding to handle emojis
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('web_ui.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Flask app setup
app = Flask(__name__)
app.config['SECRET_KEY'] = 'teacher-agent-secret-key'
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Queues for communication between web UI and teacher agent
user_input_queue = queue.Queue()  # User inputs from web → teacher agent
llm_output_queue = queue.Queue()  # LLM responses from teacher agent → web

# Store active session info
active_session = {
    'running': False,
    'thread': None
}

@app.route('/')
def index():
    """Serve the chat interface"""
    return render_template('chat.html')

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info(f"Client connected")
    emit('connected', {'data': 'Connected to Teacher Agent'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info(f"Client disconnected")

@socketio.on('start_session')
def handle_start_session():
    """Start a new teaching session"""
    global active_session
    
    if active_session['running']:
        emit('error', {'message': 'Session already running'})
        return
    
    logger.info("Starting new teaching session")
    
    # Start teacher agent in a separate thread
    active_session['running'] = True
    active_session['thread'] = threading.Thread(target=run_teacher_agent, daemon=True)
    active_session['thread'].start()
    
    # Start output monitor thread
    threading.Thread(target=monitor_llm_output, daemon=True).start()
    
    emit('session_started', {'message': 'Teaching session started'})

@socketio.on('send_message')
def handle_send_message(data):
    """Receive user message and queue it for teacher agent"""
    user_message = data.get('message', '').strip()
    
    if not user_message:
        return
    
    if not active_session['running']:
        emit('error', {'message': 'No active session. Please start a session first.'})
        return
    
    logger.info(f"User message queued: {user_message}")
    
    # Echo user message to chat
    emit('user_message', {'message': user_message, 'timestamp': datetime.now().isoformat()})
    
    # Queue the input for teacher agent
    user_input_queue.put(user_message)

def monitor_llm_output():
    """Monitor LLM output queue and send to web clients"""
    while active_session['running']:
        try:
            # Wait for LLM response
            output = llm_output_queue.get(timeout=1)
            
            logger.info(f"Sending LLM output to web: {output[:100]}...")
            
            # Send to web clients
            socketio.emit('llm_response', {
                'message': output,
                'timestamp': datetime.now().isoformat()
            })
            
        except queue.Empty:
            continue
        except Exception as e:
            logger.error(f"Error monitoring output: {e}")

def run_teacher_agent():
    """Run teacher_agent.py with web UI integration"""
    try:
        # Import teacher agent components
        from teacher_agent import main as teacher_main
        
        logger.info("Starting teacher agent...")
        
        # Create new event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Run teacher agent with custom input/output handlers
        loop.run_until_complete(teacher_main_with_web_io())
        
    except Exception as e:
        logger.error(f"Error running teacher agent: {e}", exc_info=True)
        socketio.emit('error', {'message': f'Session error: {str(e)}'})
    finally:
        active_session['running'] = False
        socketio.emit('session_ended', {'message': 'Teaching session ended'})

async def teacher_main_with_web_io():
    """
    Modified version of teacher_agent main() that uses web queues for I/O
    Instead of terminal input/output, uses user_input_queue and llm_output_queue
    """
    import os
    import warnings
    from pathlib import Path
    from dotenv import load_dotenv
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    import google.generativeai as genai
    from memory import memory
    from action import ActionLayer
    
    # Warning suppression
    warnings.filterwarnings("ignore")
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
    
    # Load environment from absolute path
    env_path = Path(__file__).parent / '.env'
    load_dotenv(dotenv_path=env_path)
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(f"GEMINI_API_KEY or GOOGLE_API_KEY not found. Tried loading from: {env_path}")
    
    genai.configure(api_key=api_key)
    
    # Initialize model
    model = genai.GenerativeModel("gemini-2.0-flash-exp")
    
    # Initialize memory
    user_memory = memory()
    
    # MCP server setup
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "--with", "mcp", "mcp", "run", "teacher_mcp_server.py"],
        env=None
    )
    
    # Connect to MCP server
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # Initialize ActionLayer
            action_layer = ActionLayer(session, user_memory)
            
            # Patch action_layer's get_user_input to use web queue instead of terminal
            original_execute_tool = action_layer.execute_tool_call
            
            async def web_execute_tool_call(tool_name, arguments):
                """Intercept get_user_input calls to use web queue"""
                if tool_name == "get_user_input":
                    # Get the prompt from arguments
                    prompt = arguments.get('prompt', 'Please provide input:')
                    # Send prompt to web
                    llm_output_queue.put(prompt)
                    # Wait for user input from web
                    try:
                        user_response = user_input_queue.get(timeout=300)  # 5 min timeout
                        return [user_response]
                    except queue.Empty:
                        return ["I need more time to think"]
                else:
                    # Use original implementation for other tools
                    return await original_execute_tool(tool_name, arguments)
            
            # Replace the method
            action_layer.execute_tool_call = web_execute_tool_call
            
            # Main teaching loop - use teacher_agent.py's actual flow
            iteration = 0
            max_iterations = 100
            last_user_input = None
            
            # Build system prompt (same as teacher_agent.py)
            try:
                tools_list = await session.list_tools()
                tools = tools_list.tools if hasattr(tools_list, 'tools') else []
                tools_description = "\\n".join([f"- {tool.name}: {tool.description}" for tool in tools])
            except:
                tools_description = "Error loading tools"
            
            system_prompt = f"""You are "Teacher Agent" — a friendly educator that collects user info, teaches topics simply, gives quizzes, and emails reports.

Tools:
{tools_description}

### OBJECTIVE
• Collect user facts (name, age, interests, goals).  
• Teach a user-selected topic in 5 steps (max), suitable for a 5th-grade student.  
• Include understanding checks, a short quiz, and an emailed learning report.

### FLOW
#### 0. USER INFO (Optional)
Have a short conversation (2–3 turns) to learn any volunteered facts.  
Store all revealed preferences, goals, interests, or personal details.  
Do NOT force answers.

#### 1. TOPIC SELECTION
Greet user, optionally use their name/interests.  
Ask:
FUNCTION_CALL: get_user_input | "What topic would you like to learn today?"

### 2. TEACHING LOOP (Up to 5 Steps)
For each step:
1. **Reasoning:** Decide the next simple subtopic.  
2. **Explain:** Use clear, short, 5th-grade language with examples.  
3. **Self-check:** Ensure explanation is simple, correct, on-topic.  
4. **Ask understanding:**  
   FUNCTION_CALL: get_user_input | "Did you understand this step, or should I simplify?"

Decision:
• If unclear → re-explain more simply.  
• If clear → continue.  
• If topic finished → go to quiz.

Fallback:
• If user response unclear → ask for clarification.

When fully explained:
FUNCTION_CALL: exit_session | "Topic explanation complete. Moving to quiz."

### 3. QUIZ (3–4 Questions)
For each question:
1. Ask: FUNCTION_CALL: get_user_input | "Question: ..."
2. Evaluate:
   • Correct → praise.  
   • Incorrect → give correct answer.
3. Track score.

### 4. REPORT + EMAIL
Create a friendly, motivating email with:
• Subject line  
• Greeting  
• Quiz Questions + User Answers + Correct Answers  
• Score Summary  
• Suggestions for Improvement  
• Notes from explained topic  
• Motivational closing  

Ask for email:
FUNCTION_CALL: get_user_input | "Please share your email to receive your report."

Send report (FINAL STEP):
FUNCTION_CALL: send_report_email | <email> | learning_report | <report_text>

IMPORTANT: After sending the email report, the session automatically ends.

### TOOL USE RULES
• Tool calls must follow:  
  FUNCTION_CALL: tool_name | param1 | param2 | ...  
• Keep reasoning text separate from tool syntax."""
            
            # Trigger initial welcome from LLM by sending empty start signal
            current_query = "START_SESSION"
            
            while iteration < max_iterations and active_session['running']:
                iteration += 1
                
                try:
                    # If not initial start, wait for user input
                    if current_query != "START_SESSION":
                        try:
                            current_query = user_input_queue.get(timeout=2)
                        except queue.Empty:
                            continue
                    
                    if not current_query or not current_query.strip():
                        continue
                    
                    last_user_input = current_query
                    
                    # Run 4 cognitive stages
                    # Stage 1: PERCEPTION
                    action_layer.process_user_input_with_perception(current_query)
                    
                    # Stage 2: MEMORY
                    stored_facts = action_layer.recall_user_facts()
                    memory_context = action_layer.get_memory_context() if stored_facts else ""
                    
                    # Stage 3: DECISION
                    decision_result = action_layer.make_contextual_decision(current_query)
                    decision_context = decision_result.get('enriched_prompt', '') if decision_result else ""
                    
                    # Combine contexts
                    base_query = f"User said: {current_query}"
                    full_query = base_query + memory_context + decision_context
                    
                    # Stage 4: ACTION - Get LLM response
                    prompt = f"{system_prompt}\\n\\nQuery: {full_query}"
                    
                    try:
                        response = await asyncio.wait_for(
                            model.generate_content_async(prompt),
                            timeout=30.0
                        )
                        response_text = response.text.strip()
                        
                        # Check if it's a FUNCTION_CALL
                        if "FUNCTION_CALL:" in response_text:
                            # Extract the function call line
                            for line in response_text.split('\\n'):
                                line = line.strip()
                                if line.startswith("FUNCTION_CALL:"):
                                    func_call = line.replace("FUNCTION_CALL:", "").strip()
                                    parts = [p.strip() for p in func_call.split("|")]
                                    func_name = parts[0]
                                    
                                    if func_name == "get_user_input":
                                        # Send the prompt to user
                                        prompt_text = parts[1] if len(parts) > 1 else "Please provide input:"
                                        llm_output_queue.put(prompt_text)
                                    elif func_name == "send_report_email":
                                        # Email sent - end session
                                        llm_output_queue.put("✅ Learning report sent! Great job learning today!")
                                        await asyncio.sleep(2)
                                        break
                                    elif func_name == "exit_session":
                                        # Continue to quiz
                                        llm_output_queue.put("Great! Now let's test what you learned with a quick quiz.")
                                    break
                        else:
                            # Regular response - send to web
                            llm_output_queue.put(response_text)
                        
                    except Exception as e:
                        logger.error(f"Error generating response: {e}")
                        await asyncio.sleep(5)
                        continue
                    
                except Exception as e:
                    logger.error(f"Error in loop: {e}")
                    continue
            
            # Session ended
            llm_output_queue.put("Thank you for learning with me today! Session complete.")

if __name__ == '__main__':
    print("=" * 70)
    print("                    🌐 TEACHER AGENT WEB UI")
    print("=" * 70)
    print()
    print("✅ Starting web server...")
    print("🌐 Open your browser to: http://localhost:5000")
    print("📝 All logs saved to: web_ui.log")
    print()
    print("=" * 70)
    print()
    
    # Run Flask-SocketIO server
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
