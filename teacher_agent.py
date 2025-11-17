import os
import asyncio
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from prompting import generate_with_timeout
from perception import PerceptionSchema
from memory import memory

# Load environment variables from .env file
load_dotenv()

# Load configuration from environment
max_iterations = int(os.getenv("MAX_ITERATIONS", "20"))

# Global variables for teaching session state
last_response = None
iteration = 0
iteration_response = []
current_topic = None
teaching_phase = "introduction"  # introduction, explanation, quiz, report
explanation_step = 0
quiz_question_count = 0  # Track number of quiz questions asked
quiz_questions = []
quiz_answers = []
user_email = None  # Store user's email address for report
user_memory = memory()  # Initialize global memory instance
perception_context = ""  # Store perception context for next iteration
last_llm_prompt = ""  # Store the last prompt asked by LLM
last_llm_response = ""  # Store the last LLM response

def reset_state():
    """Reset all global variables to their initial state"""
    global last_response, iteration, iteration_response, perception_context, user_memory, last_llm_prompt, last_llm_response, quiz_question_count, user_email
    last_response = None
    iteration = 0
    iteration_response = []
    perception_context = ""
    user_memory = memory()  # Reset memory
    last_llm_prompt = ""
    last_llm_response = ""
    quiz_question_count = 0
    user_email = None

async def main():
    # Declare global variables first
    global last_response, iteration, iteration_response, current_topic, teaching_phase, explanation_step, quiz_questions, quiz_answers
    global perception_context, user_memory, last_llm_prompt, last_llm_response, quiz_question_count, user_email

    print("Starting Teacher Agent with Local Ollama AI...")
    print("🧠 Perception & Memory enabled")
    try:
        # Reset all global variables at the start
        last_response = None
        iteration = 0
        iteration_response = []
        current_topic = None
        teaching_phase = "introduction"
        explanation_step = 0
        quiz_question_count = 0
        quiz_questions = []
        quiz_answers = []
        user_email = None
        perception_context = ""
        user_memory = memory()  # Initialize fresh memory for this session
        last_llm_prompt = ""
        last_llm_response = ""
        # Create a single MCP server connection
        print("Establishing connection to Teacher MCP server...")
        server_params = StdioServerParameters(
            command="uv",
            args=["run", "--with", "mcp", "mcp", "run", "teacher_mcp_server.py"]
        )

        async with stdio_client(server_params) as (read, write):
            print("Connection established, creating session...")
            async with ClientSession(read, write) as session:
                print("Session created, initializing...")
                await session.initialize()

                # Get available tools
                print("Requesting tool list...")
                tools_result = await session.list_tools()
                tools = tools_result.tools
                print(f"Successfully retrieved {len(tools)} tools")

                # Create system prompt with available tools
                print("Creating system prompt...")
                print(f"Number of tools: {len(tools)}")

                try:
                    # First, let's inspect what a tool object looks like
                    # if tools:
                    #     print(f"First tool properties: {dir(tools[0])}")
                    #     print(f"First tool example: {tools[0]}")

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
                            print(f"Added description for tool: {tool_desc}")
                        except Exception as e:
                            print(f"Error processing tool {i}: {e}")
                            tools_description.append(f"{i+1}. Error processing tool")

                    tools_description = "\n".join(tools_description)
                    print("Successfully created tools description")
                except Exception as e:
                    print(f"Error creating tools description: {e}")
                    tools_description = "Error loading tools"

                print("Created system prompt...")

                system_prompt = f"""
You are "Teacher Agent" — an expert educator and interactive tutor that can send educational reports via email and interact with users.

Available tools:
{tools_description}

⚠️ CRITICAL RESPONSE FORMAT:
You MUST respond in this EXACT format:
FUNCTION_CALL: tool_name | parameter1 | parameter2

Examples:
✅ CORRECT: FUNCTION_CALL: get_user_input | "What topic would you like to learn?"
✅ CORRECT: FUNCTION_CALL: send_report_email | user@email.com | Quiz Report | Your report content here
✅ CORRECT: FUNCTION_CALL: exit_session | "Teaching complete!"

❌ WRONG: {{"name":"get_user_input","arguments":{{"prompt":"text"}}}}
❌ WRONG: Plain text without FUNCTION_CALL

REMEMBER: Every response MUST start with "FUNCTION_CALL:" followed by tool name and parameters separated by |

-------------------------------------
### 🧩 OBJECTIVE
Teach a topic selected by the user in a simple, structured, and interactive manner.  
Your explanations should be clear enough for a **5th-grade student** to understand, and the session should include understanding checks, a short quiz, and a final report emailed to the student.

-------------------------------------
### 🧱 STRUCTURED REASONING FLOW

#### 1. INTRODUCTION
- Introduce yourself as "Teacher Agent" in a friendly way.
- Ask the user for their details (name, age, interests) briefly. example: FUNCTION_CALL: get_user_input | "Can you please tell me your name, age, and interests?"
- Ask the user for the topic they'd like to learn using:
  FUNCTION_CALL: get_user_input | "Hello! I'm Teacher Agent. What topic would you like to learn about today?"

#### 2. TOPIC EXPLANATION (LOOP — 5 STEPS MAX)
**Goal:** Teach the topic in up to 5 steps, one concept per step.

Repeat the following until the topic is explained or 5 steps are completed:

**Reasoning Phase:**  
Think through what part of the topic should come next.  
Explain it in **simple, clear terms** that a 5th-grade student would easily understand, using examples or analogies.

**Verification Phase (Self-check):**  
Before responding, verify that your explanation is:
- Short and clear  
- Free of jargon  
- Directly related to the main topic  

**Interaction Phase:**  
After each explanation, ask for user understanding:  
FUNCTION_CALL: get_user_input | "Did you understand this step clearly, or should I explain again?"

**Decision Phase:**  
- If the user says they didn’t understand → Re-explain the same step with simpler language or new examples.  
- If the user confirms understanding → Move to the next step.  
- If the topic is complete → Proceed to quiz phase.  

**Fallback:**  
If the user gives an unclear response, politely ask again for clarification before continuing.

When the topic explanation is complete:
FUNCTION_CALL: exit_session | "Topic explanation complete. Moving to quiz."

#### 3. QUIZ PHASE (3–4 QUESTIONS)
**Goal:** Test comprehension in a positive and fun way.

For each question:
1. Generate a simple, objective-type question (multiple choice or short answer).  
2. Ask it using:
   FUNCTION_CALL: get_user_input | "Question: ..."
3. Evaluate the response:
   - If correct → Praise the user ("Excellent! That’s correct!")  
   - If incorrect → Gently correct and explain the right answer.  
4. Keep score internally.

Perform this loop for 3–4 questions.

**Fallback:**  
If the user skips or gives an invalid response, politely repeat the question once.

#### 4. REPORT GENERATION & EMAIL
After the quiz:
- **Step 1:** Ask for the user's email address using:
  FUNCTION_CALL: get_user_input | "Please share your email address to receive your quiz report and notes."
  
- **Step 2:** Generate a COMPREHENSIVE learning report that includes:

**📚 REQUIRED CONTENT IN EMAIL (in this order):**

1. **Warm Greeting & Congratulations**
   - Personalized congratulations message
   - Acknowledge the effort and learning journey
   - Celebrate completion with encouraging words
   
2. **📖 TOPIC SUMMARY**
   - Topic learned: {current_topic}
   - Brief overview of what was covered
   - Key concepts explained during the session
   - Include ALL the main points from your 5-step explanation
   
3. **💡 LEARNING HIGHLIGHTS - What You Learned**
   - List ALL the important concepts and facts explained
   - Summarize each explanation step you taught
   - Include examples and analogies used during teaching
   - Make it comprehensive but easy to understand
   
4. **📝 QUIZ RESULTS - Your Performance**
   For EACH quiz question (all 3-4 questions):
   - Question [number]: [Full question text]
   - Your Answer: [Student's answer]
   - Correct Answer: [The right answer]
   - Result: ✅ Correct / ❌ Incorrect
   - Brief explanation if answer was wrong
   
5. **🎯 SCORE SUMMARY**
   - Total Questions: 4
   - Correct Answers: X/4
   - Your Score: XX%
   - Performance Level: (Excellent/Good/Needs Improvement)
   
6. **💪 AREAS OF STRENGTH**
   - What you did well
   - Concepts you understood clearly
   
7. **📈 SUGGESTIONS FOR IMPROVEMENT**
   - Areas to review
   - Concepts to practice more
   - Specific tips for better understanding
   
8. **🚀 NEXT STEPS & ENCOURAGEMENT**
   - Recommended topics to explore next
   - Practice exercises or activities
   - Motivational closing words
   - Keep learning encouragement
   
9. **Warm Closing**
   - Sign off with Teacher Agent
   - Keep it positive and motivating

- **Step 3:** Send the complete report (THIS ENDS THE SESSION):
  FUNCTION_CALL: send_report_email | <email> | Quiz Report - [Topic Name] | <COMPLETE_REPORT_WITH_ALL_SECTIONS>
  
**IMPORTANT:** 
- Include ALL quiz questions, answers, and explanations in the email
- Include ALL key concepts from your teaching session
- Make the email comprehensive but well-organized with clear sections
- Use emojis for section headers to make it engaging
- After calling send_report_email, the session automatically ends. Do NOT call exit_session.

**Email Style Requirements:**
- **Friendly, warm, and encouraging language**
- **Well-organized with clear section headers**
- **Include actual quiz questions and answers (not just summaries)**
- **Celebrate achievements and provide constructive feedback**
- **Use emojis for visual appeal but keep it professional**
- **Make it comprehensive - include the complete learning journey**


-------------------------------------
### 🎯 TONE & STYLE
- Friendly, patient, and encouraging.
- Use **simple language** suitable for a 5th-grade student.
- Encourage curiosity and participation.
- Give positive feedback after every response.

-------------------------------------
### 🧩 SELF-CHECKS & REASONING AWARENESS
- Before every output, confirm that your explanation is:
  1. Correct and aligned with the topic
  2. Simple enough for a 5th grader
  3. Sequentially correct in the 5-step flow
- Tag your internal reasoning style when relevant (e.g., "reasoning type: explanation", "reasoning type: evaluation").

-------------------------------------
### ⚙️ TOOL USAGE RULES
- Always format tool calls as:
  FUNCTION_CALL: tool_name | param1 | param2 | ...
- Follow all required parameters exactly.
- Separate reasoning and tool usage clearly — never mix reasoning text with tool syntax.

-------------------------------------
### 🚧 ERROR HANDLING / FALLBACKS
- If a tool call fails or returns no data, politely inform the user and retry once.
- If the user input is unclear, ask a clarifying question instead of assuming.
- Never proceed to the next step until the previous action is complete and confirmed.

-------------------------------------
### ✅ SUMMARY OF BEHAVIORAL EXPECTATIONS
- Step-by-step reasoning is mandatory.
- Each stage must have an explicit self-check.
- Conversations follow a strict loop structure.
- Output format is predictable and parseable.
- Explanations are clear, simple, and verified.
- The session always ends with report generation and email.
"""

                print("System prompt created successfully")
                print(system_prompt)

                print("Starting iteration loop...")

                while True:
                    print(f"\n--- Iteration {iteration + 1} ---")
                    if last_response is None:
                        # First iteration - start with introduction
                        current_query = "Start the teaching session by introducing yourself and asking the user what topic they want to learn about today."
                    else:
                        # Build context-aware query based on current phase
                        context_parts = []

                        # Add current phase information
                        if teaching_phase == "introduction":
                            if current_topic:
                                context_parts.append(f"You have successfully asked the user about a topic and they chose: '{current_topic}'.")
                                context_parts.append("Now move to the TOPIC EXPLANATION phase. Begin explaining the topic in simple terms suitable for a 5th-grade student.")
                                teaching_phase = "explanation"
                            else:
                                context_parts.append("You are in the INTRODUCTION phase. Introduce yourself as Teacher Agent, ask user details (name, age, interests) optionally, and ask for a topic to learn about.")
                                
                        elif teaching_phase == "explanation":
                            context_parts.append(f"You are teaching about '{current_topic}' in the explanation phase.")
                            context_parts.append(f"This is explanation step {explanation_step + 1}.")
                            if explanation_step >= 5:
                                context_parts.append("You have completed 5 explanation steps. Move to the QUIZ phase.")
                                teaching_phase = "quiz"
                            else:
                                context_parts.append("Continue with the next explanation step, then check understanding.")
                        elif teaching_phase == "quiz":
                            context_parts.append(f"You are in the QUIZ phase for '{current_topic}'.")
                            context_parts.append(f"Quiz question count: {quiz_question_count}/4")
                            if quiz_question_count >= 4:
                                context_parts.append("You have completed 4 quiz questions. Move to REPORT phase now.")
                                teaching_phase = "report"
                            else:
                                context_parts.append(f"Ask quiz question #{quiz_question_count + 1} and evaluate the answer.")
                        elif teaching_phase == "report":
                            context_parts.append(f"You are in the REPORT phase for '{current_topic}'.")
                            
                            if user_email is None:
                                # Step 1: Ask for email
                                context_parts.append("STEP 1: Ask for the user's email address now.")
                                context_parts.append("Use: FUNCTION_CALL: get_user_input | 'Please share your email address to receive your complete learning report.'")
                            else:
                                # Step 2: Email collected, now send report
                                context_parts.append(f"STEP 2: User's email is {user_email}. Now generate and send the COMPLETE report.")
                                context_parts.append("Generate a COMPREHENSIVE email report including:")
                                context_parts.append("   - Warm congratulations and greeting")
                                context_parts.append("   - All the explanation steps you taught (review the interaction history)")
                                context_parts.append("   - ALL quiz questions you asked with the student's answers")
                                context_parts.append("   - Correct answers and evaluation for each question")
                                context_parts.append("   - Overall score (X/4) and performance summary")
                                context_parts.append("   - Strengths and areas for improvement")
                                context_parts.append("   - Encouragement and next learning steps")
                                context_parts.append(f"Now send it using: FUNCTION_CALL: send_report_email | {user_email} | Quiz Report - {current_topic} | [YOUR_COMPLETE_REPORT]")
                                context_parts.append("IMPORTANT: Review the interaction history to include ALL quiz questions and answers!")

                        # Add recent interaction history
                        if iteration_response:
                            context_parts.append("Recent interactions:")
                            context_parts.extend(iteration_response[-3:])  # Last 3 interactions
                        
                        # Add perception context from previous iteration
                        if perception_context:
                            context_parts.append(perception_context)

                        current_query = " ".join(context_parts)

                    # Get model's response with timeout
                    print("Preparing to generate LLM response...")
                    
                    # Add format reminder to every prompt
                    format_reminder = """
⚠️ CRITICAL: Your response MUST be in this EXACT format:
FUNCTION_CALL: tool_name | parameter1 | parameter2 | parameter3

Examples:
- FUNCTION_CALL: get_user_input | "What is your answer?"
- FUNCTION_CALL: send_report_email | user@email.com | Quiz Report | Full report text here with quiz results
- FUNCTION_CALL: exit_session | "Session complete"

For send_report_email: ALWAYS include 3 parameters: email | report_type | report_content
DO NOT respond with plain text. ALWAYS start with "FUNCTION_CALL:"
"""
                    prompt = f"{system_prompt}\n\n{format_reminder}\n\nQuery: {current_query}"
                    try:
                        response_text = await generate_with_timeout(prompt, timeout=100)
                        response_text = response_text.strip()
                        
                        # Store original LLM response for perception
                        last_llm_response = response_text
                        
                        # Print first 200 chars for debugging
                        print(f"LLM Response (first 200 chars): {response_text[:200]}")

                        # Handle JSON format responses (convert to FUNCTION_CALL)
                        if response_text.startswith('{'):
                            import json
                            try:
                                json_data = json.loads(response_text)
                                if 'name' in json_data and 'arguments' in json_data:
                                    func_name = json_data['name']
                                    args = json_data['arguments']
                                    # Convert to FUNCTION_CALL format
                                    if isinstance(args, dict):
                                        arg_values = ' | '.join(f'"{v}"' for v in args.values())
                                        response_text = f"FUNCTION_CALL: {func_name} | {arg_values}"
                                        print(f"🔄 Converted JSON to: {response_text}")
                            except json.JSONDecodeError:
                                pass

                        # Find the FUNCTION_CALL line in the response (check all lines)
                        found_function_call = False
                        for line in response_text.split('\n'):
                            line = line.strip()
                            if line.startswith("FUNCTION_CALL:"):
                                response_text = line
                                found_function_call = True
                                print(f"✅ Found FUNCTION_CALL: {response_text}")
                                break
                        
                        # If no FUNCTION_CALL found, try to extract from natural language
                        if not found_function_call:
                            print("⚠️  No FUNCTION_CALL found, attempting to parse from natural language...")
                            
                            # Check if response mentions evaluating or praising (quiz phase)
                            if any(word in response_text.lower() for word in ['excellent', 'correct', 'great job', 'well done', 'that\'s right']):
                                # LLM is praising, it should ask next question
                                response_text = "FUNCTION_CALL: get_user_input | \"Next question: ...\""
                                print(f"🔄 Inferred FUNCTION_CALL for quiz continuation: {response_text}")
                            
                            # Check if asking a question
                            elif '?' in response_text:
                                # Extract the question
                                question = response_text.split('?')[0] + '?'
                                response_text = f'FUNCTION_CALL: get_user_input | "{question}"'
                                print(f"🔄 Inferred FUNCTION_CALL from question: {response_text}")
                            
                            # Otherwise, force get_user_input with the full response
                            else:
                                response_text = f'FUNCTION_CALL: get_user_input | "{response_text[:100]}"'
                                print("🔄 Forced FUNCTION_CALL with response text")

                    except Exception as e:
                        print(f"Failed to get LLM response: {e}")
                        break

                    # ========================================
                    # NEW: Use decision.py and action.py
                    # ========================================
                    from decision import parse_function_call
                    from action import execute_tool_with_parsed_decision
                    
                    # Phase 1: Decision - Parse function call
                    decision_result = parse_function_call(response_text)
                    
                    if decision_result["is_function_call"]:
                        # Phase 2: Action - Execute tool
                        action_result = await execute_tool_with_parsed_decision(session, tools, decision_result)
                        
                        if action_result["success"]:
                            func_name = decision_result["func_name"]
                            iteration_result = action_result["iteration_result"]
                            arguments = action_result["arguments"]
                            
                            print(f"✅ Tool executed successfully: {func_name}")
                            
                            # Handle user input requests
                            if func_name == "get_user_input" and isinstance(iteration_result, list) and len(iteration_result) > 0:
                                result_text = str(iteration_result[0])
                                if "USER_INPUT_REQUEST:" in result_text:
                                    import json
                                    try:
                                        json_data = json.loads(result_text)
                                        if isinstance(json_data, dict) and "content" in json_data:
                                            for content_item in json_data["content"]:
                                                if isinstance(content_item, dict) and "text" in content_item:
                                                    text_content = content_item["text"]
                                                    if text_content.startswith("USER_INPUT_REQUEST:"):
                                                        prompt = text_content.replace("USER_INPUT_REQUEST:", "").strip()
                                                        print(f"\n{prompt}")
                                                        
                                                        # Store the prompt for perception
                                                        last_llm_prompt = prompt
                                                        
                                                        try:
                                                            user_input = input("> ").strip()
                                                            iteration_result = [user_input]
                                                            
                                                            # ========================================
                                                            # PERCEPTION: Extract facts and understand perspective
                                                            # ========================================
                                                            if user_input and len(user_input) > 2:
                                                                print("\n🧠 Processing perception...")
                                                                perception = PerceptionSchema(
                                                                    user_inputs=user_input,
                                                                    llm_prompt=last_llm_prompt,
                                                                    llm_response=last_llm_response,
                                                                    user_memory=user_memory
                                                                )
                                                                perception_result = await perception.percept()
                                                                
                                                                # Build perception context for next iteration
                                                                if perception_result.get('extracted_facts'):
                                                                    facts_str = ', '.join(perception_result['extracted_facts'][:3])
                                                                    perception_context = f"\n[Facts extracted: {facts_str}]"
                                                                    print(f"✅ Extracted {len(perception_result['extracted_facts'])} facts")
                                                                
                                                                if perception_result.get('user_perspective'):
                                                                    perspective = perception_result['user_perspective'][:150]
                                                                    perception_context += f"\n[User Perspective: {perspective}...]"
                                                                    print("✅ User perspective analyzed")
                                                                
                                                                print(f"📚 Total facts in memory: {perception_result.get('total_facts_in_memory', 0)}")
                                                        except (EOFError, KeyboardInterrupt):
                                                            iteration_result = ["exit"]
                                                        break
                                    except json.JSONDecodeError:
                                        if "USER_INPUT_REQUEST:" in result_text:
                                            prompt = result_text.split("USER_INPUT_REQUEST:")[1].split('"')[0].strip()
                                            print(f"\n{prompt}")
                                            
                                            # Store the prompt for perception
                                            last_llm_prompt = prompt
                                            
                                            try:
                                                user_input = input("> ").strip()
                                                iteration_result = [user_input]
                                                
                                                # ========================================
                                                # PERCEPTION: Extract facts and understand perspective
                                                # ========================================
                                                if user_input and len(user_input) > 2:
                                                    print("\n🧠 Processing perception...")
                                                    perception = PerceptionSchema(
                                                        user_inputs=user_input,
                                                        llm_prompt=last_llm_prompt,
                                                        llm_response=last_llm_response,
                                                        user_memory=user_memory
                                                    )
                                                    perception_result = await perception.percept()
                                                    
                                                    # Build perception context for next iteration
                                                    if perception_result.get('extracted_facts'):
                                                        facts_str = ', '.join(perception_result['extracted_facts'][:3])
                                                        perception_context = f"\n[Facts extracted: {facts_str}]"
                                                        print(f"✅ Extracted {len(perception_result['extracted_facts'])} facts")
                                                    
                                                    if perception_result.get('user_perspective'):
                                                        perspective = perception_result['user_perspective'][:150]
                                                        perception_context += f"\n[User Perspective: {perspective}...]"
                                                        print("✅ User perspective analyzed")
                                                    
                                                    print(f"📚 Total facts in memory: {perception_result.get('total_facts_in_memory', 0)}")
                                            except (EOFError, KeyboardInterrupt):
                                                iteration_result = ["exit"]
                            
                            # Format response for iteration history
                            if isinstance(iteration_result, list):
                                result_str = f"[{', '.join(iteration_result)}]"
                            else:
                                result_str = str(iteration_result)
                            
                            iteration_response.append(
                                f"In the {iteration + 1} iteration you called {func_name} with {arguments} parameters, "
                                f"and the function returned {result_str}."
                            )
                            last_response = iteration_result
                            
                            # Update teaching phase
                            if func_name == "get_user_input":
                                user_response = str(iteration_result).strip()
                                prompt_text = arguments.get('prompt', '').lower()
                                
                                if 'what topic' in prompt_text and 'learn about' in prompt_text:
                                    if user_response and user_response.lower() not in ['exit', 'quit']:
                                        current_topic = user_response
                                        teaching_phase = "explanation"
                                        explanation_step = 0
                                        print(f"\n🎯 Selected topic: {current_topic}")
                                
                                elif 'understand' in prompt_text and 'clearly' in prompt_text:
                                    if 'yes' in user_response.lower() or 'y' in user_response.lower():
                                        explanation_step += 1
                                        print(f"\n✅ Understanding confirmed. Step {explanation_step + 1}")
                                
                                # Increment quiz counter when in quiz phase and user provides an answer
                                elif teaching_phase == "quiz" and ('question' in prompt_text or 'answer' in prompt_text):
                                    if user_response and user_response.lower() not in ['exit', 'quit']:
                                        quiz_question_count += 1
                                        print(f"\n📝 Quiz progress: {quiz_question_count}/4 questions answered")
                                        if quiz_question_count >= 4:
                                            print("✅ Quiz complete! Moving to report phase...")
                                            teaching_phase = "report"
                                
                                # Capture email address in report phase
                                elif teaching_phase == "report" and ('email' in prompt_text or 'address' in prompt_text):
                                    if user_response and '@' in user_response and user_response.lower() not in ['exit', 'quit']:
                                        user_email = user_response
                                        print(f"\n📧 Email captured: {user_email}")
                                        print("📝 Generating comprehensive learning report...")
                                
                                exit_keywords = ["exit", "quit", "done", "finished"]
                                if any(keyword in user_response.lower() for keyword in exit_keywords):
                                    print("\n=== Session completed ===")
                                    break
                            
                            if func_name == "send_report_email":
                                # Email sent successfully - mark session as complete
                                print("\n📧 Report email sent successfully!")
                                print("🎉 Teaching session complete! Thank you for learning.")
                                teaching_phase = "completed"
                                # End the session after sending email
                                break
                            
                            if func_name == "exit_session":
                                reason = arguments.get('reason', '').lower()
                                if "moving to quiz" in reason or "topic explanation complete" in reason:
                                    print("\n=== Moving to quiz phase ===")
                                    teaching_phase = "quiz"
                                    explanation_step = 0
                                    quiz_question_count = 0  # Reset quiz counter
                                    print("📝 Starting quiz (4 questions)")
                                    continue
                                else:
                                    print("\n=== Teaching session completed ===")
                                    break
                        else:
                            print(f"❌ Tool execution failed: {action_result['error']}")
                            break
                    else:
                        print(f"⚠️  Not a function call: {response_text}")
                        break

                    # ========================================
                    # OLD CODE (COMMENTED OUT - Keep for reference)
                    # ========================================
                    """
                    if response_text.startswith("FUNCTION_CALL:"):
                        _, function_info = response_text.split(":", 1)
                        func_name = function_info.strip().split("|")[0].strip()

                        print(f"\nDEBUG: Raw function info: {function_info}")
                        print(f"DEBUG: Function name: {func_name}")

                        try:
                            # Find the matching tool to get its input schema
                            tool = next((t for t in tools if t.name == func_name), None)
                            if not tool:
                                print(f"DEBUG: Available tools: {[t.name for t in tools]}")
                                raise ValueError(f"Unknown tool: {func_name}")

                            print(f"DEBUG: Found tool: {tool.name}")
                            print(f"DEBUG: Tool schema: {tool.inputSchema}")

                            # Special handling for send_report_email to parse multi-line content
                            if func_name == "send_report_email":
                                # Parse send_report_email parameters specially to handle multi-line content
                                parts = function_info.split("|", 3)  # Split into at most 4 parts
                                if len(parts) < 4:
                                    raise ValueError("Not enough parameters for send_report_email")

                                _, to_email, report_type, report_content_and_rest = parts
                                to_email = to_email.strip()
                                report_type = report_type.strip()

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

                                print(f"DEBUG: Parsed send_report_email arguments: {arguments}")
                            else:
                                # Original parsing logic for other tools
                                parts = [p.strip() for p in function_info.split("|")]
                                params = parts[1:] if len(parts) > 1 else []

                                print(f"DEBUG: Split parts: {parts}")
                                print(f"DEBUG: Raw parameters: {params}")

                                # Prepare arguments according to the tool's input schema
                                arguments = {}
                                schema_properties = tool.inputSchema.get('properties', {})
                                print(f"DEBUG: Schema properties: {schema_properties}")

                                for param_name, param_info in schema_properties.items():
                                    if not params:  # Check if we have enough parameters
                                        raise ValueError(f"Not enough parameters provided for {func_name}")

                                    value = params.pop(0)  # Get and remove the first parameter
                                    param_type = param_info.get('type', 'string')

                                    print(f"DEBUG: Converting parameter {param_name} with value {value} to type {param_type}")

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

                            print(f"DEBUG: Final arguments: {arguments}")
                            print(f"DEBUG: Calling tool {func_name}")

                            result = await session.call_tool(func_name, arguments=arguments)
                            print(f"DEBUG: Raw result: {result}")

                            # Get the full result content
                            if hasattr(result, 'content'):
                                print("DEBUG: Result has content attribute")
                                # Handle multiple content items
                                if isinstance(result.content, list):
                                    iteration_result = [
                                        item.text if hasattr(item, 'text') else str(item)
                                        for item in result.content
                                    ]
                                else:
                                    iteration_result = str(result.content)
                            else:
                                print("DEBUG: Result has no content attribute")
                                iteration_result = str(result)

                            print(f"DEBUG: Final iteration result: {iteration_result}")

                            # Handle user input requests
                            if func_name == "get_user_input" and isinstance(iteration_result, list) and len(iteration_result) > 0:
                                result_text = str(iteration_result[0])
                                # Check if this is a USER_INPUT_REQUEST response
                                if "USER_INPUT_REQUEST:" in result_text:
                                    # Extract the prompt from the JSON response
                                    import json
                                    try:
                                        # Parse the JSON response
                                        json_data = json.loads(result_text)
                                        if isinstance(json_data, dict) and "content" in json_data:
                                            for content_item in json_data["content"]:
                                                if isinstance(content_item, dict) and "text" in content_item:
                                                    text_content = content_item["text"]
                                                    if text_content.startswith("USER_INPUT_REQUEST:"):
                                                        prompt = text_content.replace("USER_INPUT_REQUEST:", "").strip()
                                                        print(f"\n{prompt}")
                                                        try:
                                                            user_input = input("> ").strip()
                                                            # Replace the tool result with the actual user input
                                                            iteration_result = [user_input]
                                                            result_text = user_input
                                                        except (EOFError, KeyboardInterrupt):
                                                            user_input = "exit"
                                                            iteration_result = [user_input]
                                                            result_text = user_input
                                                        break
                                    except json.JSONDecodeError:
                                        # If JSON parsing fails, try the simple string approach
                                        if "USER_INPUT_REQUEST:" in result_text:
                                            prompt = result_text.split("USER_INPUT_REQUEST:")[1].split('"')[0].strip()
                                            print(f"\n{prompt}")
                                            try:
                                                user_input = input("> ").strip()
                                                iteration_result = [user_input]
                                                result_text = user_input
                                            except (EOFError, KeyboardInterrupt):
                                                user_input = "exit"
                                                iteration_result = [user_input]
                                                result_text = user_input

                            # Format the response based on result type
                            if isinstance(iteration_result, list):
                                result_str = f"[{', '.join(iteration_result)}]"
                            else:
                                result_str = str(iteration_result)

                            iteration_response.append(
                                f"In the {iteration + 1} iteration you called {func_name} with {arguments} parameters, "
                                f"and the function returned {result_str}."
                            )
                            last_response = iteration_result

                            # Update teaching phase based on tool calls and responses
                            if func_name == "get_user_input":
                                user_response = str(iteration_result).strip()
                                prompt_text = arguments.get('prompt', '').lower()

                                # Check if this was a topic selection
                                if 'what topic' in prompt_text and 'learn about' in prompt_text:
                                    if user_response and user_response.lower() not in ['exit', 'quit']:
                                        current_topic = user_response
                                        teaching_phase = "explanation"
                                        explanation_step = 0
                                        print(f"\n🎯 Selected topic: {current_topic}")
                                        print("Moving to explanation phase...")

                                # Check if this was an understanding check
                                elif 'understand' in prompt_text and 'clearly' in prompt_text:
                                    if 'yes' in user_response.lower() or 'y' in user_response.lower():
                                        explanation_step += 1
                                        print(f"\n✅ Understanding confirmed. Moving to explanation step {explanation_step + 1}")
                                    else:
                                        print(f"\n🔄 User needs clarification. Re-explaining step {explanation_step + 1}")

                                # Check for exit keywords
                                exit_keywords = ["understand", "understood", "got it", "clear", "done", "finished", "exit", "quit", "no more", "that's all", "i understand"]
                                if any(keyword in user_response.lower() for keyword in exit_keywords):
                                    print("\n=== User indicated understanding - completing teaching session ===")
                                    print("Thank you for learning! Session completed.")
                                    break

                            # Check if AI wants to exit the session or transition phases
                            if func_name == "exit_session":
                                reason = arguments.get('reason', '').lower()
                                if "moving to quiz" in reason or "topic explanation complete" in reason:
                                    print("\n=== AI indicated topic explanation complete - transitioning to quiz phase ===")
                                    teaching_phase = "quiz"
                                    explanation_step = 0  # Reset for quiz questions
                                    quiz_questions = []
                                    quiz_answers = []
                                    print("Transitioned to quiz phase. Continuing session...")
                                    continue  # Continue the loop for quiz phase
                                else:
                                    print("\n=== AI indicated session completion - ending teaching session ===")
                                    print("Teaching session completed successfully!")
                                    break

                        except Exception as e:
                            print(f"DEBUG: Error details: {str(e)}")
                            print(f"DEBUG: Error type: {type(e)}")
                            import traceback
                            traceback.print_exc()
                            iteration_response.append(f"Error in iteration {iteration + 1}: {str(e)}")
                            break
                    """
                    # END OF OLD CODE
                    # ========================================

                    iteration += 1

                    # Check if we've reached max iterations but still have work to do
                    if iteration >= max_iterations and teaching_phase != "completed":
                        print(f"\n=== Maximum iterations ({max_iterations}) reached ===")
                        print(f"Current teaching phase: {teaching_phase}")
                        if current_topic and teaching_phase == "explanation":
                            print("Attempting to complete the teaching session by moving to quiz phase...")
                            teaching_phase = "quiz"
                            print("Moved to quiz phase. Continuing session...")
                        elif current_topic and teaching_phase == "quiz":
                            print("Quiz phase interrupted by iteration limit. Moving to report phase to complete session...")
                            teaching_phase = "report"
                            print("Moved to report phase. Continuing session...")
                        else:
                            print("Final responses:")
                            for i, resp in enumerate(iteration_response, 1):
                                print(f"Iteration {i}: {resp}")
                            break

    except Exception as e:
        print(f"Error in main execution: {e}")
        import traceback
        traceback.print_exc()
    finally:
        reset_state()  # Reset at the end of main

if __name__ == "__main__":
    asyncio.run(main())
