"""
===============================================================================
                    ACTION LAYER - HELPER METHODS MODULE
===============================================================================

This module provides HELPER METHODS that support the 4 cognitive stages 
orchestrated by teacher_agent.py (the main file).

The ActionLayer class contains helper methods organized by cognitive stage:

    1️⃣  PERCEPTION HELPERS
        - process_user_input_with_perception()
        - get_user_perspective_context()
        
    2️⃣  MEMORY HELPERS
        - store_user_fact()
        - recall_user_facts()
        - get_memory_context()
        
    3️⃣  DECISION HELPERS
        - make_contextual_decision()
        - build_context_aware_prompt()
        
    4️⃣  ACTION HELPERS
        - handle_user_input_action()
        - handle_store_candidate_action()
        - execute_tool_call()
        - build_phase_context()

IMPORTANT: This is NOT the main orchestrator. The main orchestration happens
in teacher_agent.py which explicitly calls these helper methods in sequence
for each of the 4 cognitive stages.

===============================================================================
"""

import json
import asyncio
import logging
from typing import Dict, Any, Optional, List
from perception import PerceptionSchema
from memory import memory
from decision import make_decision_with_context

# Get logger from teacher_agent
logger = logging.getLogger('teacher_agent')


class ActionLayer:
    """
    ActionLayer provides HELPER METHODS for the 4 cognitive stages.
    
    This class does NOT orchestrate - it provides reusable methods that are
    called by teacher_agent.py (the main orchestrator).
    
    Usage:
        action_layer = ActionLayer(session, user_memory)
        
        # Stage 1: Perception
        perception_result = action_layer.process_user_input_with_perception(user_input)
        
        # Stage 2: Memory
        facts = action_layer.recall_user_facts()
        
        # Stage 3: Decision
        decision = action_layer.make_contextual_decision(user_input)
        
        # Stage 4: Action
        result = await action_layer.handle_user_input_action(arguments)
    """
    
    def __init__(self, session, user_memory: memory):
        """
        Initialize ActionLayer with MCP session and memory
        
        Args:
            session: MCP ClientSession for tool calls
            user_memory: Memory instance for storing user facts
        """
        self.session = session
        self.user_memory = user_memory
        self.current_topic = None
        self.teaching_phase = "user_info_collection"
        self.explanation_step = 0
        self.quiz_questions = []
        self.quiz_answers = []
        self.user_info_collected = False
        self.user_profile = {}
    
    # ========================================
    # STAGE 1 HELPERS: PERCEPTION
    # ========================================
    
    async def process_user_input_with_perception(self, user_response: str) -> Dict[str, Any]:
        """
        PERCEPTIVE LAYER: Process user input using perception to extract facts
        
        Args:
            user_response: User's text input
            
        Returns:
            Dict with perception analysis (facts, perspective)
        """
        if not user_response or len(user_response) <= 2:
            return {"facts": [], "perspective": None}
        
        # Skip perception for simple responses
        skip_keywords = ['yes', 'no', 'ok', 'okay', 'exit', 'quit', 'skip', 'pass', 'next']
        if user_response.lower() in skip_keywords:
            return {"facts": [], "perspective": None}
        
        try:
            # Create perception instance
            perception = PerceptionSchema(
                user_inputs=user_response,
                user_memory=self.user_memory
            )
            
            # Run perception analysis (extracts facts and stores them)
            await perception.percept()
            
            # Get stored facts and perspective
            facts = perception.get_stored_facts()
            perspective = await perception.understand_user_perspective()
            
            logger.info(f"\n🔍 PERCEPTION: Extracted {len(facts)} fact(s) from user input")
            
            return {
                "facts": facts,
                "perspective": perspective
            }
        except Exception as e:
            logger.error(f"Perception processing error: {e}")
            return {"facts": [], "perspective": None}
    
    async def get_user_perspective_context(self) -> Optional[str]:
        """
        PERCEPTIVE LAYER: Get user perspective from stored facts
        
        Returns:
            String with user perspective analysis or None
        """
        stored_facts = self.user_memory.recall()
        if not stored_facts or len(stored_facts) == 0:
            return None
        
        try:
            perception = PerceptionSchema(
                user_inputs="",
                user_memory=self.user_memory
            )
            perspective = await perception.understand_user_perspective()
            return perspective
        except Exception as e:
            logger.error(f"Error getting perspective: {e}")
            return None
    
    # ========================================
    # STAGE 2 HELPERS: MEMORY
    # ========================================
    
    def store_user_fact(self, fact: str) -> bool:
        """
        MEMORY LAYER: Store a user fact in memory
        
        Args:
            fact: Fact to store
            
        Returns:
            True if stored successfully
        """
        try:
            self.user_memory.store(fact)
            logger.info(f"💾 MEMORY: Stored fact - {fact[:50]}...")
            return True
        except Exception as e:
            logger.error(f"Memory storage error: {e}")
            return False
    
    def recall_user_facts(self) -> List[str]:
        """
        MEMORY LAYER: Recall all stored user facts
        
        Returns:
            List of stored facts
        """
        facts = self.user_memory.recall()
        logger.info(f"💾 MEMORY: Retrieved {len(facts)} fact(s)")
        return facts
    
    def get_memory_context(self) -> str:
        """
        MEMORY LAYER: Get formatted memory context for prompts
        
        Returns:
            Formatted string with all user facts
        """
        facts = self.recall_user_facts()
        if not facts:
            return ""
        
        context_parts = ["\n=== USER PROFILE FROM MEMORY ==="]
        context_parts.extend(facts)
        context_parts.append("=== END USER PROFILE ===\n")
        
        return "\n".join(context_parts)
    
    # ========================================
    # STAGE 3 HELPERS: DECISION
    # ========================================
    
    async def make_contextual_decision(self, user_input: str) -> Dict[str, Any]:
        """
        DECISION LAYER: Make decision based on perception and memory
        
        Args:
            user_input: User's input text
            
        Returns:
            Dict with decision, enriched_prompt, user_intent
        """
        try:
            decision_result = await make_decision_with_context(
                user_input=user_input,
                user_memory=self.user_memory,
                current_phase=self.teaching_phase
            )
            
            logger.info(f"\n🎯 DECISION: {decision_result['decision'][:80]}...")
            logger.info(f"   Intent: {decision_result['user_intent']}")
            
            return decision_result
        except Exception as e:
            logger.error(f"Decision making error: {e}")
            return {
                "decision": "Continue with current context",
                "enriched_prompt": "",
                "user_intent": "unknown"
            }
    
    async def build_context_aware_prompt(self, base_query: str, last_user_input: Optional[str] = None) -> str:
        """
        DECISION LAYER: Build enriched prompt with perception and memory
        
        Args:
            base_query: Base query string
            last_user_input: Last user input for decision making
            
        Returns:
            Enriched prompt with context
        """
        # Add memory context
        memory_context = self.get_memory_context()
        if memory_context:
            base_query = f"{base_query}\n{memory_context}"
        
        # Add perspective context
        perspective = await self.get_user_perspective_context()
        if perspective:
            base_query = f"{base_query}\n\n=== USER PERSPECTIVE ===\n{perspective}\n=== END PERSPECTIVE ===\n"
        
        # Add decision context
        if last_user_input:
            decision_result = await self.make_contextual_decision(last_user_input)
            if decision_result.get('enriched_prompt'):
                base_query = f"{base_query}\n\n{decision_result['enriched_prompt']}"
        
        return base_query
    
    # ========================================
    # STAGE 4 HELPERS: ACTION EXECUTION
    # ========================================
    
    async def execute_tool_call(self, func_name: str, arguments: Dict[str, Any]) -> Any:
        """
        ACTION LAYER: Execute tool call via MCP session
        
        Args:
            func_name: Name of tool to call
            arguments: Tool arguments
            
        Returns:
            Tool execution result
        """
        logger.info(f"🔧 ACTION: Executing {func_name}")
        result = await self.session.call_tool(func_name, arguments=arguments)
        
        # Extract content from result
        if hasattr(result, 'content'):
            if isinstance(result.content, list):
                return [
                    item.text if hasattr(item, 'text') else str(item)
                    for item in result.content
                ]
            else:
                return str(result.content)
        return str(result)
    
    async def handle_user_input_action(self, arguments: Dict[str, Any]) -> str:
        """
        ACTION LAYER: Handle get_user_input action with perception
        
        Args:
            arguments: Tool arguments with prompt
            
        Returns:
            User's input text
        """
        result = await self.execute_tool_call("get_user_input", arguments)
        
        # Parse USER_INPUT_REQUEST responses
        if isinstance(result, list) and len(result) > 0:
            result_text = str(result[0])
            
            if "USER_INPUT_REQUEST:" in result_text:
                try:
                    json_data = json.loads(result_text)
                    if isinstance(json_data, dict) and "content" in json_data:
                        for content_item in json_data["content"]:
                            if isinstance(content_item, dict) and "text" in content_item:
                                text_content = content_item["text"]
                                if text_content.startswith("USER_INPUT_REQUEST:"):
                                    prompt = text_content.replace("USER_INPUT_REQUEST:", "").strip()
                                    logger.info(f"\n{prompt}")
                                    try:
                                        user_input = input("> ").strip()
                                        result = [user_input]
                                        result_text = user_input
                                    except (EOFError, KeyboardInterrupt):
                                        user_input = "exit"
                                        result = [user_input]
                                        result_text = user_input
                                    break
                except json.JSONDecodeError:
                    if "USER_INPUT_REQUEST:" in result_text:
                        prompt = result_text.split("USER_INPUT_REQUEST:")[1].split('"')[0].strip()
                        logger.info(f"\n{prompt}")
                        try:
                            user_input = input("> ").strip()
                            result = [user_input]
                            result_text = user_input
                        except (EOFError, KeyboardInterrupt):
                            user_input = "exit"
                            result = [user_input]
                            result_text = user_input
        
        # Get the user response
        user_response = str(result[0]) if isinstance(result, list) else str(result)
        user_response = user_response.strip()
        
        # Process with perception (Layer 1)
        if user_response and len(user_response) > 2:
            self.process_user_input_with_perception(user_response)
        
        # Check for topic selection
        prompt_text = arguments.get('prompt', '').lower()
        if 'what topic' in prompt_text and 'learn about' in prompt_text:
            if user_response and user_response.lower() not in ['exit', 'quit']:
                self.current_topic = user_response
                self.teaching_phase = "explanation"
                self.explanation_step = 0
                logger.info(f"\n🎯 Selected topic: {self.current_topic}")
        
        # Check for understanding confirmation
        elif 'understand' in prompt_text and 'clearly' in prompt_text:
            if 'yes' in user_response.lower() or 'y' in user_response.lower():
                self.explanation_step += 1
                logger.info(f"\n✅ Understanding confirmed. Step {self.explanation_step + 1}")
            else:
                logger.info(f"\n🔄 Clarification needed. Re-explaining step {self.explanation_step + 1}")
        
        return user_response
    
    async def handle_store_candidate_action(self, arguments: Dict[str, Any]) -> str:
        """
        ACTION LAYER: Handle store_candidate_data action
        
        Args:
            arguments: Candidate data to store
            
        Returns:
            Storage confirmation message
        """
        result = await self.execute_tool_call("store_candidate_data", arguments)
        
        # Mark user info as collected
        self.user_info_collected = True
        
        # Store in user profile
        self.user_profile = {
            'username': arguments.get('username', ''),
            'full_name': arguments.get('full_name', ''),
            'age': arguments.get('age', ''),
            'gender': arguments.get('gender', '')
        }
        
        # Also store in memory
        for key, value in self.user_profile.items():
            if value:
                self.store_user_fact(f"{key.replace('_', ' ').title()}: {value}")
        
        logger.info("\n✅ User profile stored")
        logger.info(f"✅ Total facts in memory: {len(self.recall_user_facts())}")
        
        return str(result)
    
    async def handle_exit_session_action(self, arguments: Dict[str, Any]) -> Dict[str, bool]:
        """
        ACTION LAYER: Handle exit_session action
        
        Args:
            arguments: Exit reason and details
            
        Returns:
            Dict with should_continue and phase_transition flags
        """
        reason = arguments.get('reason', '').lower()
        
        if "moving to quiz" in reason or "topic explanation complete" in reason:
            logger.info("\n=== Transitioning to quiz phase ===")
            self.teaching_phase = "quiz"
            self.explanation_step = 0
            self.quiz_questions = []
            self.quiz_answers = []
            return {"should_continue": True, "phase_transition": True}
        else:
            logger.info("\n=== Teaching session completed ===")
            return {"should_continue": False, "phase_transition": False}
    
    def check_exit_keywords(self, user_response: str) -> bool:
        """
        ACTION LAYER: Check if user wants to exit
        
        Args:
            user_response: User's response text
            
        Returns:
            True if user wants to exit
        """
        exit_keywords = [
            "understand", "understood", "got it", "clear", 
            "done", "finished", "exit", "quit", 
            "no more", "that's all", "i understand"
        ]
        
        if any(keyword in user_response.lower() for keyword in exit_keywords):
            logger.info("\n=== User indicated understanding - completing session ===")
            return True
        return False
    
    def build_phase_context(self, iteration_response: List[str]) -> str:
        """
        ACTION LAYER: Build context query based on current teaching phase
        
        Args:
            iteration_response: History of iteration responses
            
        Returns:
            Context-aware query string
        """
        context_parts = []
        
        # Phase-specific context
        if self.teaching_phase == "user_info_collection":
            interaction_count = len([r for r in iteration_response if 'get_user_input' in r])
            if self.user_info_collected or interaction_count >= 3:
                context_parts.append("You've had a good conversation with the user.")
                context_parts.append("Now move to INTRODUCTION phase and ask what topic they want to learn.")
                self.teaching_phase = "introduction"
                self.user_info_collected = True
            else:
                context_parts.append("Have a friendly conversation to get to know the user.")
                context_parts.append("All questions are optional. After 2-3 exchanges, ask about the learning topic.")
        
        elif self.teaching_phase == "introduction":
            if self.current_topic:
                context_parts.append(f"User chose topic: '{self.current_topic}'")
                context_parts.append("Move to TOPIC EXPLANATION phase. Explain in simple terms for 5th graders.")
                self.teaching_phase = "explanation"
            else:
                context_parts.append("You are in INTRODUCTION phase. Ask for a topic to learn about.")
        
        elif self.teaching_phase == "explanation":
            context_parts.append(f"Teaching '{self.current_topic}' - Step {self.explanation_step + 1}")
            if self.explanation_step >= 5:
                context_parts.append("Completed 5 explanation steps. Move to QUIZ phase.")
                self.teaching_phase = "quiz"
            else:
                context_parts.append("Continue with next explanation step, then check understanding.")
        
        elif self.teaching_phase == "quiz":
            context_parts.append(f"QUIZ phase for '{self.current_topic}'")
            context_parts.append("Ask quiz questions and evaluate. After 3-4 questions, move to REPORT phase.")
        
        elif self.teaching_phase == "report":
            context_parts.append(f"REPORT phase for '{self.current_topic}'")
            context_parts.append("Generate final report and send via email.")
        
        # Add recent interaction history
        if iteration_response:
            context_parts.append("\nRecent interactions:")
            context_parts.extend(iteration_response[-3:])
        
        return " ".join(context_parts)
    
    def get_initial_query(self) -> str:
        """
        ACTION LAYER: Get initial conversation query
        
        Returns:
            Initial greeting and introduction query
        """
        return (
            "This is your FIRST interaction. You MUST respond with a FUNCTION_CALL. "
            "Use: FUNCTION_CALL: get_user_input | \"Hello! I'm Teacher Agent, your friendly tutor. What should I call you?\" "
            "Remember: NEVER respond with plain text. ALWAYS use FUNCTION_CALL format."
        )
    
    def format_result_string(self, result: Any) -> str:
        """
        ACTION LAYER: Format result for display
        
        Args:
            result: Result from tool execution
            
        Returns:
            Formatted string
        """
        if isinstance(result, list):
            return f"[{', '.join(str(r) for r in result)}]"
        return str(result)
    
    def should_transition_phase(self, iteration: int) -> bool:
        """
        ACTION LAYER: Check if phase transition needed due to max iterations
        
        Args:
            iteration: Current iteration number
            
        Returns:
            True if phase was transitioned
        """
        if self.teaching_phase == "explanation":
            logger.info("Attempting to complete by moving to quiz phase...")
            self.teaching_phase = "quiz"
            return True
        elif self.teaching_phase == "quiz":
            logger.info("Moving to report phase to complete session...")
            self.teaching_phase = "report"
            return True
        return False


# ========================================
# STANDALONE HELPER FUNCTIONS
# ========================================

def execute_action(action_layer: ActionLayer, func_name: str, arguments: Dict[str, Any]) -> Any:
    """
    Execute action based on function name
    
    Args:
        action_layer: ActionLayer instance
        func_name: Function name to execute
        arguments: Function arguments
        
    Returns:
        Execution result
    """
    # Map function names to action methods
    action_map = {
        "get_user_input": action_layer.handle_user_input_action,
        "store_candidate_data": action_layer.handle_store_candidate_action,
        "exit_session": action_layer.handle_exit_session_action,
    }
    
    # Get the action method or use default execute_tool_call
    action_method = action_map.get(func_name, action_layer.execute_tool_call)
    
    # Execute (handle both sync and async)
    if asyncio.iscoroutinefunction(action_method):
        return asyncio.create_task(action_method(arguments))
    else:
        return action_method(arguments)


async def execute_tool_with_parsed_decision(session, tools: List, decision_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute MCP tool based on parsed decision from decision.py
    
    Args:
        session: MCP ClientSession
        tools: List of available MCP tools
        decision_result: Parsed decision from parse_function_call()
        
    Returns:
        Dict with:
        - success: bool
        - result: tool execution result
        - iteration_result: formatted result for iteration history
        - error: error message if failed
    """
    if not decision_result.get("is_function_call"):
        return {
            "success": False,
            "error": "Not a function call",
            "result": None,
            "iteration_result": None
        }
    
    func_name = decision_result["func_name"]
    function_info = decision_result["function_info"]
    
    print(f"\n[Action] Executing: {func_name}")
    
    try:
        # Find matching tool
        tool = next((t for t in tools if t.name == func_name), None)
        if not tool:
            available_tools = [t.name for t in tools]
            return {
                "success": False,
                "error": f"Unknown tool: {func_name}. Available: {available_tools}",
                "result": None,
                "iteration_result": None
            }
        
        print(f"[Action] Found tool: {tool.name}")
        
        # Parse arguments based on tool type
        if func_name == "send_report_email":
            arguments = _parse_send_report_email_args(function_info)
        else:
            arguments = _parse_standard_args(function_info, tool.inputSchema)
        
        print(f"[Action] Arguments: {arguments}")
        
        # Execute tool
        result = await session.call_tool(func_name, arguments=arguments)
        
        # Format result
        if hasattr(result, 'content'):
            if isinstance(result.content, list):
                iteration_result = [
                    item.text if hasattr(item, 'text') else str(item)
                    for item in result.content
                ]
            else:
                iteration_result = str(result.content)
        else:
            iteration_result = str(result)
        
        return {
            "success": True,
            "result": result,
            "iteration_result": iteration_result,
            "arguments": arguments,
            "error": None
        }
        
    except Exception as e:
        print(f"[Action] Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "result": None,
            "iteration_result": None
        }


def _parse_send_report_email_args(function_info: str) -> Dict[str, str]:
    """Parse send_report_email arguments (special handling for multi-line)"""
    parts = function_info.split("|", 3)
    if len(parts) < 4:
        raise ValueError("Not enough parameters for send_report_email")
    
    _, to_email, report_type, report_content_and_rest = parts
    
    remaining_parts = [p.strip() for p in report_content_and_rest.strip().split("|")]
    
    return {
        'to': to_email.strip(),
        'report_type': report_type.strip(),
        'report_content': remaining_parts[0] if remaining_parts else "",
        'subject': remaining_parts[1] if len(remaining_parts) > 1 else "",
        'cc': remaining_parts[2] if len(remaining_parts) > 2 else "",
        'bcc': remaining_parts[3] if len(remaining_parts) > 3 else ""
    }


def _parse_standard_args(function_info: str, input_schema: Dict) -> Dict[str, Any]:
    """Parse standard function arguments based on schema"""
    parts = [p.strip() for p in function_info.split("|")]
    params = parts[1:] if len(parts) > 1 else []
    
    arguments = {}
    schema_properties = input_schema.get('properties', {})
    
    for param_name, param_info in schema_properties.items():
        if not params:
            raise ValueError(f"Not enough parameters provided")
        
        value = params.pop(0)
        param_type = param_info.get('type', 'string')
        
        # Convert to appropriate type
        if param_type == 'integer':
            arguments[param_name] = int(value)
        elif param_type == 'number':
            arguments[param_name] = float(value)
        elif param_type == 'array':
            if isinstance(value, str):
                value = value.strip('[]').split(',')
            arguments[param_name] = [int(x.strip()) for x in value]
        else:
            # Strip quotes from string values
            if isinstance(value, str) and value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            arguments[param_name] = str(value)
    
    return arguments
    
