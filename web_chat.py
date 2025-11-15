"""
Web Chat Interface for Teacher Agent
Shows only LLM-user interactions in a clean chat window
Uses the ACTUAL teacher_agent.py logic (4 cognitive stages)
"""

from flask import Flask, render_template, session
from flask_socketio import SocketIO, emit
import asyncio
import os
import sys
import uuid
from datetime import datetime
import logging

# Import the REAL teacher agent components
from action import ActionLayer
from memory import memory
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-here')
socketio = SocketIO(app, cors_allowed_origins="*")

# Store active sessions
active_sessions = {}

# Configure logging - only errors to console, everything else to file
file_handler = logging.FileHandler('web_chat.log', encoding='utf-8')
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.ERROR)
console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))

logging.basicConfig(
    level=logging.DEBUG,
    handlers=[file_handler, console_handler]
)
logger = logging.getLogger('web_chat')


class ChatSession:
    """Manages a single chat session with the REAL teacher agent"""
    
    def __init__(self, session_id):
        self.session_id = session_id
        self.user_memory = memory()  # Memory for this session
        self.mcp_session = None  # Will be initialized when needed
        self.action_layer = None  # Will be initialized with MCP session
        self.chat_history = []
        self.created_at = datetime.now()
        self.session_complete = False
        self._initialized = False
        
    def add_message(self, role, content):
        """Add a message to chat history"""
        message = {
            'role': role,  # 'user' or 'assistant'
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        self.chat_history.append(message)
        return message
    
    async def _initialize_mcp(self):
        """Initialize MCP session and action layer"""
        if self._initialized:
            return
            
        try:
            # Start MCP server
            server_params = StdioServerParameters(
                command="uv",
                args=["run", "--with", "mcp", "mcp", "run", "teacher_mcp_server.py"],
                env=None
            )
            
            # Create stdio client and get read/write streams
            self._stdio_context = stdio_client(server_params)
            read, write = await self._stdio_context.__aenter__()
            
            # Create ClientSession from streams
            self._session_context = ClientSession(read, write)
            self.mcp_session = await self._session_context.__aenter__()
            
            # Initialize the session
            await self.mcp_session.initialize()
            
            # Initialize ActionLayer with session and memory
            self.action_layer = ActionLayer(self.mcp_session, self.user_memory)
            self._initialized = True
            logger.info(f"MCP session initialized for {self.session_id}")
            
        except Exception as e:
            logger.error(f"Failed to initialize MCP: {e}", exc_info=True)
            raise
    
    async def process_user_message(self, user_message):
        """Process user message using REAL teacher agent logic (4 cognitive stages)"""
        try:
            if self.session_complete:
                return "Teaching session has been completed. Please refresh to start a new session."
            
            # Initialize MCP session on first message
            if not self._initialized:
                await self._initialize_mcp()
            
            # Add user message to history
            self.add_message('user', user_message)
            
            # Instead of calling handle_user_input_action (which waits for terminal input),
            # we need to simulate what teacher_agent's main loop does:
            # 1. Process input with perception
            # 2. Store/recall from memory  
            # 3. Make decision
            # 4. Get LLM response
            
            # Import the LLM generation function
            from teacher_agent import generate_with_timeout
            
            # Stage 1: PERCEPTION - Extract facts
            _ = self.action_layer.process_user_input_with_perception(user_message)
            
            # Stage 2: MEMORY - Store and recall
            stored_facts = self.action_layer.recall_user_facts()
            memory_context = self.action_layer.get_memory_context() if stored_facts else ""
            
            # Stage 3: DECISION - Context-aware decision
            decision_result = self.action_layer.make_contextual_decision(user_message)
            decision_context = decision_result.get('enriched_prompt', '') if decision_result else ""
            
            # Build the prompt (similar to teacher_agent.py main loop)
            # System prompt for the teacher agent
            system_prompt = """You are "Teacher Agent" — a friendly educator that collects user info, teaches topics simply, gives quizzes, and emails reports.

OBJECTIVE:
• Collect user facts (name, age, interests, goals).
• Teach a user-selected topic in 5 steps (max), suitable for a 5th-grade student.
• Include understanding checks, a short quiz, and an emailed learning report.

FLOW:
1. USER INFO: Have a short conversation to learn about the user
2. TOPIC SELECTION: Ask what topic they'd like to learn
3. TEACHING LOOP: Teach in simple steps with understanding checks
4. QUIZ: Give 3-4 questions and track score
5. REPORT + EMAIL: Create and send learning report (FINAL STEP - session ends after this)

STYLE:
• Friendly, patient, encouraging
• Always use simple language
• Give positive reinforcement

IMPORTANT: After sending the email report, the session automatically ends.
"""
            
            base_query = system_prompt + f"\n\nUser: {user_message}\n\nRespond naturally as the teacher agent:"
            
            full_prompt = base_query + memory_context + decision_context
            
            # Stage 4: ACTION - Get LLM response
            logger.info(f"Generating response for session {self.session_id}...")
            response = await generate_with_timeout(full_prompt, timeout=20)
            assistant_message = response.text.strip()
            
            # Add assistant response to history
            self.add_message('assistant', assistant_message)
            
            # Check if session should end (after email sent)
            if "report sent successfully" in assistant_message.lower() or \
               "email sent" in assistant_message.lower():
                self.session_complete = True
                logger.info(f"Session {self.session_id} marked as complete")
            
            return assistant_message
            
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            error_msg = "I apologize, but I encountered an error. Please try again."
            self.add_message('assistant', error_msg)
            return error_msg


@app.route('/')
def index():
    """Serve the chat interface"""
    return render_template('chat.html')


@socketio.on('connect')
def handle_connect():
    """Handle new client connection"""
    session_id = str(uuid.uuid4())
    session['session_id'] = session_id
    active_sessions[session_id] = ChatSession(session_id)
    
    logger.info(f"New session connected: {session_id}")
    
    # Send welcome message
    welcome_msg = """👋 Hello! I'm Teacher Agent, your AI tutor.

I'm here to help you learn anything you'd like! We can:
- Have a friendly chat to get to know you
- Explore any topic you're curious about
- Work through explanations step-by-step
- Test your understanding with questions

What would you like to learn about today?"""
    
    emit('message', {
        'role': 'assistant',
        'content': welcome_msg,
        'timestamp': datetime.now().isoformat()
    })


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnect"""
    session_id = session.get('session_id')
    if session_id in active_sessions:
        del active_sessions[session_id]
        logger.info(f"Session disconnected: {session_id}")


@socketio.on('user_message')
def handle_user_message(data):
    """Handle incoming user message"""
    session_id = session.get('session_id')
    user_message = data.get('message', '').strip()
    
    if not user_message:
        return
    
    if session_id not in active_sessions:
        emit('error', {'message': 'Session not found. Please refresh the page.'})
        return
    
    chat_session = active_sessions[session_id]
    
    # Echo user message back
    emit('message', {
        'role': 'user',
        'content': user_message,
        'timestamp': datetime.now().isoformat()
    })
    
    # Show typing indicator
    emit('typing', {'typing': True})
    
    # Process message synchronously with async/await
    async def process_message():
        try:
            response = await chat_session.process_user_message(user_message)
            return response
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            raise
    
    # Run async function and emit response
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        response = loop.run_until_complete(process_message())
        loop.close()
        
        # Send response
        emit('message', {
            'role': 'assistant',
            'content': response,
            'timestamp': datetime.now().isoformat()
        })
        
        # Hide typing indicator
        emit('typing', {'typing': False})
        
    except Exception as e:
        logger.error(f"Error in message handling: {e}")
        emit('error', {'message': 'Failed to process message'})
        emit('typing', {'typing': False})


@socketio.on('clear_chat')
def handle_clear_chat():
    """Clear chat history"""
    session_id = session.get('session_id')
    if session_id in active_sessions:
        active_sessions[session_id] = ChatSession(session_id)
        emit('chat_cleared', {})


if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    print("="*70)
    print(" "*20 + "🌐 TEACHER AGENT WEB CHAT")
    print("="*70)
    print("\n✅ Starting web server...")
    print("🌐 Open your browser to: http://localhost:5000")
    print("📝 All logs saved to: web_chat.log")
    print("\n" + "="*70 + "\n")
    
    socketio.run(app, debug=False, host='0.0.0.0', port=5000)
