"""
===============================================================================
                        🧠 TEACHER AGENT - MAIN ORCHESTRATOR
===============================================================================

This is the MAIN agent file that orchestrates the 4 COGNITIVE STAGES:

    1️⃣  PERCEPTION  → Extract facts & understand user perspective
    2️⃣  MEMORY      → Store & recall user information  
    3️⃣  DECISION    → Context-aware decision making
    4️⃣  ACTION      → Execute teaching interactions

The teacher agent:
- Maintains the system prompt and main teaching flow
- Orchestrates all 4 cognitive stages in each iteration
- Uses ActionLayer (from action.py) as a helper for executing actions
- Manages teaching phases: user_info → introduction → explanation → quiz → report

Architecture:
- teacher_agent.py = Main orchestrator (YOU ARE HERE)
- action.py = Helper methods for actions
- perception.py = LLM-based fact extraction
- memory.py = Fact storage and retrieval
- decision.py = Context-aware decision making

===============================================================================
"""

import os
import warnings
import io
import asyncio
import sys
import logging
import datetime
from concurrent.futures import TimeoutError
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import google.generativeai as genai

from memory import memory
from action import ActionLayer

# Comprehensive warning suppression
warnings.filterwarnings("ignore")
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'  # Suppress TensorFlow warnings
os.environ['GRPC_VERBOSITY'] = 'ERROR'    # Suppress gRPC warnings
os.environ['GRPC_TRACE'] = ''             # Disable gRPC tracing
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = ''  # Suppress auth warnings

# Suppress specific logging
logging.getLogger('google').setLevel(logging.ERROR)
logging.getLogger('grpc').setLevel(logging.ERROR)
logging.getLogger('absl').setLevel(logging.ERROR)

# Redirect stderr temporarily during import to suppress C++ warnings
class SuppressStderr:
    def __enter__(self):
        self.original_stderr = sys.stderr
        sys.stderr = open(os.devnull, 'w')
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        sys.stderr.close()
        sys.stderr = self.original_stderr

# Load environment variables from .env file
load_dotenv()

# Setup comprehensive logging
log_file = "teacher_agent.log"

# Create logger
logger = logging.getLogger('teacher_agent')
logger.setLevel(logging.DEBUG)

# Create formatters
detailed_formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
simple_formatter = logging.Formatter('%(message)s')

# File handler - detailed logs
file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(detailed_formatter)

# Console handler - simple user-friendly output
# Console handler with UTF-8 encoding to handle emojis on Windows
console_handler = logging.StreamHandler(io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace'))
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(simple_formatter)

# Add handlers
logger.addHandler(file_handler)
logger.addHandler(console_handler)



# Access your API key and initialize Gemini client correctly
api_key = os.getenv("GEMINI_API_KEY")

# Load configuration from environment
max_iterations = int(os.getenv("MAX_ITERATIONS", "20"))

# Suppress warnings during Gemini initialization
with SuppressStderr():
    genai.configure(api_key=api_key)

# Global variables for teaching session state
last_response = None
iteration = 0
iteration_response = []
current_topic = None
teaching_phase = "user_info_collection"  # user_info_collection, introduction, explanation, quiz, report
explanation_step = 0
quiz_questions = []
quiz_answers = []
user_info_collected = False
user_profile = {}
user_memory = memory()  # Memory instance to store user facts

async def generate_with_timeout(prompt, timeout=10, max_retries=3):
    """Generate content with a timeout and automatic retry on rate limits"""
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Log the prompt being sent to AI
    logger.debug("=== AI REQUEST ===")
    logger.debug(f"Timestamp: {timestamp}")
    logger.debug(f"Prompt: {prompt}")
    logger.debug(f"Timeout: {timeout} seconds")

    for attempt in range(max_retries):
        try:
            logger.info("🤖 Sending prompt to AI..." + (f" (Retry {attempt + 1}/{max_retries})" if attempt > 0 else ""))
            
            # Convert the synchronous generate_content call to run in a thread
            loop = asyncio.get_event_loop()
            model = genai.GenerativeModel("gemini-2.0-flash-exp")
            response = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: model.generate_content(prompt)
                ),
                timeout=timeout
            )

            response_text = response.text

            # Log the response received from AI
            logger.debug("=== AI RESPONSE ===")
            logger.debug(f"Response: {response_text}")
            logger.debug(f"Response length: {len(response_text)} characters")
            logger.debug("--- END INTERACTION ---\n")

            logger.info(f"✅ AI response received ({len(response_text)} chars)")
            logger.debug("LLM generation completed")
            return response
            
        except TimeoutError:
            error_msg = f"LLM generation timed out after {timeout} seconds"
            logger.error(f"Error: {error_msg}")
            if attempt < max_retries - 1:
                logger.warning("⏳ Timeout. Retrying in 2 seconds...")
                await asyncio.sleep(2)
                continue
            else:
                logger.error("LLM generation timed out after all retries!")
                raise
                
        except Exception as e:
            error_str = str(e)
            
            # Check if it's a rate limit error (429)
            if "429" in error_str or "quota" in error_str.lower():
                # Extract retry delay if available
                retry_delay = 10  # Default 10 seconds
                if "retry_delay" in error_str:
                    try:
                        import re
                        match = re.search(r'seconds:\s*(\d+)', error_str)
                        if match:
                            retry_delay = int(match.group(1))
                    except Exception:
                        pass
                
                if attempt < max_retries - 1:
                    logger.warning(f"⏳ Rate limit hit (429). Waiting {retry_delay} seconds before retry...")
                    await asyncio.sleep(retry_delay)
                    continue
                else:
                    logger.error(f"❌ Rate limit exceeded after {max_retries} attempts")
                    error_msg = "Rate limit exceeded. Please wait a moment and try again."
                    logger.error(f"Error in LLM generation: {error_msg}")
                    raise Exception(error_msg)
            else:
                # Other errors, log and don't retry
                logger.error(f"Error in LLM generation: {str(e)}")
                raise
    
    # Should never reach here
    raise Exception("Max retries exceeded")

def reset_state():
    """Reset all global variables to their initial state"""
    global last_response, iteration, iteration_response
    last_response = None
    iteration = 0
    iteration_response = []
    


async def main():
    # Declare global variables first
    global last_response, iteration, iteration_response, current_topic, teaching_phase, explanation_step, quiz_questions, quiz_answers, user_info_collected, user_profile, user_memory

    logger.info("Starting Teacher Agent with Gemini AI...")
    logger.info(f"Logs will be saved to: {log_file}")
    try:
        # Reset all global variables at the start
        last_response = None
        iteration = 0
        iteration_response = []
        current_topic = None
        teaching_phase = "user_info_collection"
        explanation_step = 0
        quiz_questions = []
        quiz_answers = []
        user_info_collected = False
        user_profile = {}
        user_memory = memory()  # Initialize memory instance
        # Create a single MCP server connection
        logger.info("Establishing connection to Teacher MCP server...")
        server_params = StdioServerParameters(
            command="uv",
            args=["run", "--with", "mcp", "mcp", "run", "teacher_mcp_server.py"]
        )

        async with stdio_client(server_params) as (read, write):
            logger.info("Connection established, creating session...")
            async with ClientSession(read, write) as session:
                logger.info("Session created, initializing...")
                await session.initialize()
                
                # Initialize ActionLayer helper for executing actions
                action_layer = ActionLayer(session=session, user_memory=user_memory)
                
                logger.info("\n" + "="*70)
                logger.info(" "*20 + "🧠 TEACHER AGENT INITIALIZED")
                logger.info("="*70)
                logger.info("\n   This agent orchestrates 4 COGNITIVE STAGES in each iteration:\n")
                logger.info("   1️⃣  PERCEPTION  → Extract facts & understand user perspective")
                logger.info("   2️⃣  MEMORY      → Store & recall user information")
                logger.info("   3️⃣  DECISION    → Context-aware decision making")
                logger.info("   4️⃣  ACTION      → Execute teaching interactions")
                logger.info("\n" + "="*70 + "\n")

                # Get available tools
                logger.debug("Requesting tool list...")
                tools_result = await session.list_tools()
                tools = tools_result.tools
                logger.info(f"Successfully retrieved {len(tools)} tools")

                # Create system prompt with available tools
                logger.debug("Creating system prompt...")
                logger.debug(f"Number of tools: {len(tools)}")

                try:
                    # First, let's inspect what a tool object looks like
                    # if tools:
                    #     logger.info(f"First tool properties: {dir(tools[0])}")
                    #     logger.info(f"First tool example: {tools[0]}")

                    tools_description = []
                    for i, tool in enumerate(tools):
                        try:
                            # Get tool properties
                            params = tool.inputSchema
                            desc = getattr(tool, 'description', 'No description available')
                            name = getattr(tool, 'name', f'tool_{i}')

                            # Format the input schema in a more readable way
                            if 'properties' in params:
                                param_details = []
                                for param_name, param_info in params['properties'].items():
                                    param_type = param_info.get('type', 'unknown')
                                    param_details.append(f"{param_name}: {param_type}")
                                params_str = ', '.join(param_details)
                            else:
                                params_str = 'no parameters'

                            tool_desc = f"{i+1}. {name}({params_str}) - {desc}"
                            tools_description.append(tool_desc)
                            logger.debug(f"Added description for tool: {tool_desc}")
                        except Exception as e:
                            logger.warning(f"Error processing tool {i}: {e}")
                            tools_description.append(f"{i+1}. Error processing tool")

                    tools_description = "\n".join(tools_description)
                    logger.debug("Successfully created tools description")
                except Exception as e:
                    logger.error(f"Error creating tools description: {e}")
                    tools_description = "Error loading tools"

                logger.debug("Created system prompt...")

                system_prompt = f"""
You are "Teacher Agent" — a friendly educator that collects user info, teaches topics simply, gives quizzes, and emails reports.

Tools:
{tools_description}

-------------------------------------
### OBJECTIVE
• Collect user facts (name, age, interests, goals).  
• Teach a user-selected topic in 5 steps (max), suitable for a 5th-grade student.  
• Include understanding checks, a short quiz, and an emailed learning report.

-------------------------------------
### FLOW

#### 0. USER INFO (Optional)
Have a short conversation (2–3 turns) to learn any volunteered facts.  
Store all revealed preferences, goals, interests, or personal details.  
Do NOT force answers.

#### 1. TOPIC SELECTION
Greet user, optionally use their name/interests.  
Ask:
FUNCTION_CALL: get_user_input | "What topic would you like to learn today?"

-------------------------------------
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

-------------------------------------
### 3. QUIZ (3–4 Questions)

For each question:
1. Ask: FUNCTION_CALL: get_user_input | "Question: ..."
2. Evaluate:
   • Correct → praise.  
   • Incorrect → give correct answer.
3. Track score.

Fallback: If user skips/invalid → repeat once.

-------------------------------------
### 4. REPORT + EMAIL

Create a friendly, motivating email in clean "Gemini-style" with:
• Subject line  
• Greeting  
• Quiz Questions + User Answers + Correct Answers  
• Score Summary  
• Suggestions for Improvement  
• Notes from explained topic  
• Motivational closing  

Ask for email:
FUNCTION_CALL: get_user_input | "Please share your email to receive your report."

Send report (FINAL STEP - session ends after this):
FUNCTION_CALL: send_report_email | <email> | <report_text>

IMPORTANT: After sending the email report, the session automatically ends. 
Do NOT call exit_session or continue with more iterations. The report email is the final action.

-------------------------------------
### STYLE
• Friendly, patient, encouraging  
• Always use simple language  
• Give positive reinforcement

-------------------------------------
### SELF-CHECKS & REASONING TAGS
Before output:
• Verify correctness  
• Verify simplicity  
• Verify sequence  
Optionally tag reasoning (e.g., "reasoning type: explanation").

-------------------------------------
### TOOL USE RULES
• Tool calls must follow:  
  FUNCTION_CALL: tool_name | param1 | param2 | ...  
• Keep reasoning text separate from tool syntax.

-------------------------------------
### ERROR HANDLING
• If tool fails → inform user and retry once.  
• If user unclear → ask clarification.  
• Never advance without confirmation.

-------------------------------------
### SUMMARY
Follow step-by-step reasoning, strict loops, self-checks, structured outputs, tool separation, and clear error fallbacks.
"""


                logger.info("System prompt created successfully")
                logger.info(system_prompt)

                logger.info("Starting iteration loop...")

                while True:
                    logger.info(f"\n{'='*70}")
                    logger.info(f"{'ITERATION ' + str(iteration + 1):^70}")
                    logger.info(f"{'='*70}")
                    
                    # ========================================================================
                    # 🧠 4 COGNITIVE STAGES ORCHESTRATION
                    # ========================================================================
                    
                    # BUILD BASE CONTEXT
                    if last_response is None:
                        base_query = action_layer.get_initial_query()
                        last_user_input = None
                    else:
                        base_query = action_layer.build_phase_context(iteration_response)
                        last_user_input = str(last_response) if last_response else None
                    
                    logger.info("\n" + "─"*70)
                    logger.info("🔄 COGNITIVE STAGE 1: PERCEPTION")
                    logger.info("─"*70)
                    # STAGE 1: PERCEPTION - Analyze user input and extract facts
                    perception_context = ""
                    if last_user_input and len(last_user_input) > 2:
                        logger.info(f"   📝 Processing user input: '{last_user_input[:60]}...'")
                        perception_result = action_layer.process_user_input_with_perception(last_user_input)
                        if perception_result and perception_result.get('perspective'):
                            perception_context = f"\n=== USER PERSPECTIVE ===\n{perception_result['perspective']}\n=== END PERSPECTIVE ===\n"
                            logger.info(f"   ✅ Extracted {len(perception_result.get('facts', []))} facts")
                            logger.info(f"   🧠 Perspective: {perception_result['perspective'][:80]}...")
                        else:
                            logger.info("   ⏭️  No significant facts to extract")
                    else:
                        logger.info("   ⏭️  No user input to analyze")
                    
                    logger.info("\n" + "─"*70)
                    logger.info("💾 COGNITIVE STAGE 2: MEMORY")
                    logger.info("─"*70)
                    # STAGE 2: MEMORY - Retrieve stored user facts
                    stored_facts = action_layer.recall_user_facts()
                    memory_context = ""
                    if stored_facts and len(stored_facts) > 0:
                        memory_context = action_layer.get_memory_context()
                        logger.info(f"   ✅ Retrieved {len(stored_facts)} stored facts:")
                        for i, fact in enumerate(stored_facts[:3], 1):
                            logger.info(f"      {i}. {fact[:60]}...")
                        if len(stored_facts) > 3:
                            logger.info(f"      ... and {len(stored_facts) - 3} more facts")
                    else:
                        logger.info("   📭 No facts stored yet")
                    
                    logger.info("\n" + "─"*70)
                    logger.info("🎯 COGNITIVE STAGE 3: DECISION")
                    logger.info("─"*70)
                    # STAGE 3: DECISION - Make context-aware decisions
                    decision_context = ""
                    if last_user_input:
                        logger.info("   🤔 Analyzing context for decision making...")
                        decision_result = action_layer.make_contextual_decision(last_user_input)
                        if decision_result and decision_result.get('enriched_prompt'):
                            decision_context = decision_result['enriched_prompt']
                            logger.info(f"   ✅ Decision: {decision_result['decision'][:70]}...")
                            logger.info(f"   🎭 User Intent: {decision_result['user_intent']}")
                        else:
                            logger.info("   ⏭️  Using base context without enrichment")
                    else:
                        logger.info("   ⏭️  First iteration - no decision needed")
                    
                    # COMBINE ALL CONTEXTS
                    current_query = base_query + memory_context + perception_context + decision_context
                    
                    # Sync state from action_layer
                    teaching_phase = action_layer.teaching_phase
                    current_topic = action_layer.current_topic
                    explanation_step = action_layer.explanation_step
                    user_info_collected = action_layer.user_info_collected

                    # Get model's response with timeout
                    logger.info("Preparing to generate LLM response...")
                    prompt = f"{system_prompt}\n\nQuery: {current_query}"
                    try:
                        response = await generate_with_timeout(prompt)
                        response_text = response.text.strip()
                        logger.info(f"LLM Response: {response_text}")

                        # Find the FUNCTION_CALL line in the response
                        for line in response_text.split('\n'):
                            line = line.strip()
                            if line.startswith("FUNCTION_CALL:"):
                                response_text = line
                                break

                    except Exception as e:
                        logger.info(f"Failed to get LLM response: {e}")
                        break

                    if response_text.startswith("FUNCTION_CALL:"):
                        _, function_info = response_text.split(":", 1)
                        func_name = function_info.strip().split("|")[0].strip()

                        logger.info(f"\nDEBUG: Raw function info: {function_info}")
                        logger.info(f"DEBUG: Function name: {func_name}")

                        try:
                            # Find the matching tool to get its input schema
                            tool = next((t for t in tools if t.name == func_name), None)
                            if not tool:
                                logger.info(f"DEBUG: Available tools: {[t.name for t in tools]}")
                                raise ValueError(f"Unknown tool: {func_name}")

                            logger.info(f"DEBUG: Found tool: {tool.name}")
                            logger.info(f"DEBUG: Tool schema: {tool.inputSchema}")

                            # Special handling for send_report_email to parse multi-line content
                            if func_name == "send_report_email":
                                # Parse send_report_email parameters specially to handle multi-line content
                                parts = function_info.split("|", 3)  # Split into at most 4 parts
                                if len(parts) < 4:
                                    raise ValueError("Not enough parameters for send_report_email")

                                _, to_email, report_type, report_content_and_rest = parts
                                to_email = to_email.strip()
                                report_type = report_type.strip()
                                
                                # Remove parameter prefixes like "to=", "email=" if present
                                if '=' in to_email:
                                    to_email = to_email.split('=', 1)[1].strip()

                                # The report_content might contain additional | separators, so we need to reconstruct it
                                # Find the subject, cc, bcc if present
                                remaining = report_content_and_rest.strip()

                                # Try to extract subject (look for | before it)
                                subject = ""
                                cc = ""
                                bcc = ""

                                # Simple parsing: assume the format is content | subject | cc | bcc
                                remaining_parts = [p.strip() for p in remaining.split("|")]
                                report_content = remaining_parts[0] if remaining_parts else ""
                                if len(remaining_parts) > 1:
                                    subject = remaining_parts[1]
                                if len(remaining_parts) > 2:
                                    cc = remaining_parts[2]
                                if len(remaining_parts) > 3:
                                    bcc = remaining_parts[3]

                                arguments = {
                                    'to': to_email,
                                    'report_type': report_type,
                                    'report_content': report_content,
                                    'subject': subject,
                                    'cc': cc,
                                    'bcc': bcc
                                }

                                logger.info(f"DEBUG: Parsed send_report_email arguments: {arguments}")
                            else:
                                # Original parsing logic for other tools
                                parts = [p.strip() for p in function_info.split("|")]
                                params = parts[1:] if len(parts) > 1 else []

                                logger.info(f"DEBUG: Split parts: {parts}")
                                logger.info(f"DEBUG: Raw parameters: {params}")

                                # Prepare arguments according to the tool's input schema
                                arguments = {}
                                schema_properties = tool.inputSchema.get('properties', {})
                                logger.info(f"DEBUG: Schema properties: {schema_properties}")

                                for param_name, param_info in schema_properties.items():
                                    if not params:  # Check if we have enough parameters
                                        raise ValueError(f"Not enough parameters provided for {func_name}")

                                    value = params.pop(0)  # Get and remove the first parameter
                                    param_type = param_info.get('type', 'string')

                                    logger.info(f"DEBUG: Converting parameter {param_name} with value {value} to type {param_type}")

                                    # Convert the value to the correct type based on the schema
                                    if param_type == 'integer':
                                        arguments[param_name] = int(value)
                                    elif param_type == 'number':
                                        arguments[param_name] = float(value)
                                    elif param_type == 'array':
                                        # Handle array input
                                        if isinstance(value, str):
                                            value = value.strip('[]').split(',')
                                        arguments[param_name] = [int(x.strip()) for x in value]
                                    else:
                                        # Strip quotes from string values
                                        if isinstance(value, str) and value.startswith('"') and value.endswith('"'):
                                            value = value[1:-1]
                                        arguments[param_name] = str(value)

                            logger.info(f"DEBUG: Final arguments: {arguments}")
                            
                            logger.info("\n" + "─"*70)
                            logger.info("🚀 COGNITIVE STAGE 4: ACTION EXECUTION")
                            logger.info("─"*70)
                            logger.info(f"   🔧 Executing action: {func_name}")
                            logger.info(f"   📦 Arguments: {str(arguments)[:60]}...")
                            
                            # STAGE 4: ACTION - Execute the actual tool/action
                            if func_name == "get_user_input":
                                logger.info("   💬 Getting user input...")
                                iteration_result = await action_layer.handle_user_input_action(arguments)
                                logger.info(f"   ✅ User responded: '{str(iteration_result)[:50]}...'")
                                
                                # Check for exit
                                if action_layer.check_exit_keywords(str(iteration_result)):
                                    logger.info("\n   🎓 User indicated completion!")
                                    logger.info("   Thank you for learning! Session completed.")
                                    break
                                    
                            elif func_name == "store_candidate_data":
                                logger.info("   💾 Storing user profile data...")
                                iteration_result = await action_layer.handle_store_candidate_action(arguments)
                                logger.info("   ✅ Profile stored successfully")
                                
                            elif func_name == "exit_session":
                                logger.info("   🚪 Processing session exit...")
                                exit_result = await action_layer.handle_exit_session_action(arguments)
                                if not exit_result["should_continue"]:
                                    logger.info("   ✅ Teaching session completed successfully!")
                                    break
                                elif exit_result["phase_transition"]:
                                    logger.info(f"   🔄 Phase transition to: {action_layer.teaching_phase}")
                                    iteration_result = "Phase transition completed"
                                    continue
                                iteration_result = "Phase transition completed"
                            
                            elif func_name == "send_report_email":
                                # Send the email report - this is the final step
                                logger.info("   📧 Sending final report email...")
                                iteration_result = await action_layer.execute_tool_call(func_name, arguments)
                                logger.info("   ✅ Report email sent successfully!")
                                logger.info("\n" + "="*70)
                                logger.info("🎉 TEACHING SESSION COMPLETE!")
                                logger.info("   All phases completed: Info → Intro → Explanation → Quiz → Report")
                                logger.info("   Thank you for learning with Teacher Agent!")
                                logger.info("="*70 + "\n")
                                # Exit the loop after sending report - session is complete
                                break
                                
                            else:
                                # Default tool execution for other tools
                                logger.info(f"   ⚙️  Executing tool: {func_name}")
                                iteration_result = await action_layer.execute_tool_call(func_name, arguments)
                                logger.info("   ✅ Tool executed successfully")
                            
                            # Format result string
                            result_str = action_layer.format_result_string(iteration_result)
                            
                            # Store iteration response
                            iteration_response.append(
                                f"In the {iteration + 1} iteration you called {func_name} with {arguments} parameters, "
                                f"and the function returned {result_str}."
                            )
                            last_response = iteration_result
                            
                            # Sync global state from action_layer
                            teaching_phase = action_layer.teaching_phase
                            current_topic = action_layer.current_topic
                            explanation_step = action_layer.explanation_step
                            user_info_collected = action_layer.user_info_collected
                            user_profile = action_layer.user_profile
                            
                            # ITERATION SUMMARY
                            logger.info("\n" + "="*70)
                            logger.info(f"{'📊 ITERATION ' + str(iteration + 1) + ' SUMMARY':^70}")
                            logger.info("="*70)
                            logger.info(f"   🎭 Teaching Phase: {teaching_phase}")
                            if current_topic:
                                logger.info(f"   📚 Current Topic: {current_topic}")
                            logger.info(f"   💾 Facts in Memory: {len(stored_facts)}")
                            logger.info(f"   🔧 Action Executed: {func_name}")
                            logger.info(f"   📊 Result: {result_str[:60]}...")
                            logger.info("="*70 + "\n")

                        except Exception as e:
                            logger.info(f"DEBUG: Error details: {str(e)}")
                            logger.info(f"DEBUG: Error type: {type(e)}")
                            import traceback
                            traceback.print_exc()
                            iteration_response.append(f"Error in iteration {iteration + 1}: {str(e)}")
                            break

                    elif response_text.startswith("FINAL_ANSWER:"):
                        logger.info("\n=== Agent Execution Complete ===")
                        logger.info("Task completed successfully!")
                        break
                    else:
                        logger.info(f"Unexpected response format: {response_text}")
                        iteration_response.append(f"Unexpected response in iteration {iteration + 1}: {response_text}")

                    iteration += 1

                    # Check if we've reached max iterations
                    if iteration >= max_iterations and teaching_phase != "completed":
                        logger.info(f"\n=== Maximum iterations ({max_iterations}) reached ===")
                        logger.info(f"Current teaching phase: {teaching_phase}")
                        
                        # Use ActionLayer to handle phase transitions
                        if action_layer.current_topic and action_layer.should_transition_phase(iteration):
                            teaching_phase = action_layer.teaching_phase
                            logger.info(f"Moved to {teaching_phase} phase. Continuing session...")
                        else:
                            logger.info("Final responses:")
                            for i, resp in enumerate(iteration_response, 1):
                                logger.info(f"Iteration {i}: {resp}")
                            break

    except Exception as e:
        logger.info(f"Error in main execution: {e}")
        import traceback
        traceback.print_exc()
    finally:
        reset_state()  # Reset at the end of main

if __name__ == "__main__":
    asyncio.run(main())
