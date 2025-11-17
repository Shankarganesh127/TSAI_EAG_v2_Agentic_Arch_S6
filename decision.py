from typing import List, Dict, Any
from perception import PerceptionSchema
from memory import memory
from prompting import generate_with_timeout

async def make_decision_with_context(
    user_input: str,
    user_memory: memory,
    current_phase: str = "conversation"
) -> Dict[str, Any]:
    """
    Make intelligent decision for next LLM conversation using perception and memory.
    
    Args:
        user_input: Current user input/query
        user_memory: Memory instance with stored facts
        current_phase: Current conversation phase
    
    Returns:
        Dict containing decision and enriched prompt for LLM
    """
    # Step 1: Get perception analysis
    perception = PerceptionSchema(user_inputs=user_input, user_memory=user_memory)
    perception_result = await perception.percept()
    
    # Step 2: Get all stored facts from memory
    stored_facts = user_memory.recall()
    
    # Step 3: Build context for decision-making
    context = {
        "user_input": user_input,
        "extracted_facts": perception_result.get('extracted_facts', []),
        "user_perspective": perception_result.get('user_perspective', ''),
        "all_stored_facts": stored_facts,
        "current_phase": current_phase,
        "total_facts_count": len(stored_facts)
    }
    
    # Step 4: Use LLM to make decision about next action
    decision_prompt = f"""
    You are a decision-making system for an AI teacher. Analyze the context and decide the best action.
    
    === CURRENT USER INPUT ===
    {user_input}
    
    === STORED FACTS FROM MEMORY ===
    {chr(10).join(stored_facts) if stored_facts else "No facts stored yet."}
    
    === USER PERSPECTIVE (AI ANALYSIS) ===
    {perception_result.get('user_perspective', 'Not yet analyzed')}
    
    === EXTRACTED FACTS FROM CURRENT INPUT ===
    {chr(10).join(perception_result.get('extracted_facts', [])) if perception_result.get('extracted_facts') else "None"}
    
    === CURRENT PHASE ===
    {current_phase}
    
    === DECISION TASK ===
    Based on all the above information, decide:
    1. What is the user's intent?
    2. What action should the teacher take next?
    3. How should the response be personalized based on stored facts?
    4. Are there any concerns or special considerations?
    
    Provide a brief decision summary (2-3 sentences).
    """
    
    try:
        decision_summary = await generate_with_timeout(decision_prompt)
    except Exception as e:
        print(f"Error in decision making: {e}")
        decision_summary = "Continue conversation naturally based on user input."
    
    # Step 5: Build enriched prompt for next LLM interaction
    enriched_prompt = build_enriched_prompt(
        user_input=user_input,
        stored_facts=stored_facts,
        user_perspective=perception_result.get('user_perspective', ''),
        decision_summary=decision_summary,
        current_phase=current_phase
    )
    
    return {
        "decision": decision_summary,
        "enriched_prompt": enriched_prompt,
        "context": context,
        "user_intent": extract_intent_from_decision(decision_summary),
        "should_continue": True
    }


def build_enriched_prompt(
    user_input: str,
    stored_facts: List[str],
    user_perspective: str,
    decision_summary: str,
    current_phase: str
) -> str:
    """
    Build an enriched prompt for LLM with all context.
    
    Args:
        user_input: Current user input
        stored_facts: All facts from memory
        user_perspective: Perspective analysis
        decision_summary: Decision made
        current_phase: Current conversation phase
    
    Returns:
        str: Enriched prompt with full context
    """
    prompt_parts = [
        "=== CONTEXT FOR RESPONSE ===",
        "",
        f"Current Phase: {current_phase}",
        "",
        "=== USER PROFILE (FROM MEMORY) ===",
    ]
    
    if stored_facts:
        for fact in stored_facts:
            prompt_parts.append(f"- {fact}")
    else:
        prompt_parts.append("- No previous facts stored")
    
    prompt_parts.extend([
        "",
        "=== USER PERSPECTIVE (AI UNDERSTANDING) ===",
        user_perspective if user_perspective else "Not yet analyzed",
        "",
        "=== DECISION ANALYSIS ===",
        decision_summary,
        "",
        "=== CURRENT USER INPUT ===",
        user_input,
        "",
        "=== YOUR TASK ===",
        "Respond to the user in a personalized way using all the above context.",
        "Reference their interests, goals, and background where appropriate.",
        "Adapt your teaching style based on their perspective and learning preferences.",
        ""
    ])
    
    return "\n".join(prompt_parts)


def extract_intent_from_decision(decision_summary: str) -> str:
    """
    Extract user intent from decision summary.
    
    Args:
        decision_summary: Decision made by LLM
    
    Returns:
        str: Simplified user intent
    """
    decision_lower = decision_summary.lower()
    
    if any(word in decision_lower for word in ['question', 'ask', 'clarification', 'wondering']):
        return "asking_question"
    elif any(word in decision_lower for word in ['learn', 'teach', 'explain', 'understand']):
        return "wants_to_learn"
    elif any(word in decision_lower for word in ['help', 'stuck', 'confused', 'don\'t understand']):
        return "needs_help"
    elif any(word in decision_lower for word in ['done', 'finish', 'complete', 'end']):
        return "ending_session"
    else:
        return "general_conversation"


def get_next_action_recommendation(
    user_memory: memory,
    current_phase: str
) -> str:
    """
    Get recommendation for next action based on memory and phase.
    
    Args:
        user_memory: Memory instance
        current_phase: Current phase
    
    Returns:
        str: Recommended action
    """
    stored_facts = user_memory.recall()
    
    if not stored_facts or len(stored_facts) < 2:
        return "Continue gathering information about the user"
    
    if current_phase == "user_info_collection":
        if len(stored_facts) >= 3:
            return "Move to introduction and ask about learning topic"
        return "Continue learning about user preferences"
    
    if current_phase == "introduction":
        return "Ask what topic they want to learn about"
    
    if current_phase == "explanation":
        return "Continue teaching and check understanding"
    
    if current_phase == "quiz":
        return "Test understanding with questions"
    
    return "Continue natural conversation"


def parse_function_call(response_text: str) -> Dict[str, Any]:
    """
    Parse FUNCTION_CALL from LLM response and extract function details.
    
    Handles both formats:
    - FUNCTION_CALL: tool_name | param1 | param2
    - JSON: {"name":"tool_name","arguments":{"param":"value"}}
    
    Args:
        response_text: Raw LLM response text
        
    Returns:
        Dict with:
        - is_function_call: bool
        - func_name: str (function name)
        - raw_params: list (raw parameter strings)
        - function_info: str (raw function info after "FUNCTION_CALL:")
        - original_text: str (original response)
    """
    import json
    
    result = {
        "is_function_call": False,
        "func_name": None,
        "raw_params": [],
        "function_info": None,
        "original_text": response_text
    }
    
    response_text = response_text.strip()
    
    # Handle JSON format (convert to FUNCTION_CALL)
    if response_text.startswith('{'):
        try:
            json_data = json.loads(response_text)
            if 'name' in json_data and 'arguments' in json_data:
                func_name = json_data['name']
                args = json_data['arguments']
                
                # Convert to FUNCTION_CALL format
                if isinstance(args, dict):
                    arg_values = [f'"{v}"' for v in args.values()]
                    response_text = f"FUNCTION_CALL: {func_name} | " + " | ".join(arg_values)
                    print(f"🔄 [Decision] Converted JSON to: {response_text}")
        except json.JSONDecodeError:
            pass
    
    # Find FUNCTION_CALL line
    for line in response_text.split('\n'):
        line = line.strip()
        if line.startswith("FUNCTION_CALL:"):
            response_text = line
            break
    
    # Parse FUNCTION_CALL format
    if response_text.startswith("FUNCTION_CALL:"):
        result["is_function_call"] = True
        _, function_info = response_text.split(":", 1)
        result["function_info"] = function_info
        
        # Extract function name
        func_name = function_info.strip().split("|")[0].strip()
        result["func_name"] = func_name
        
        # Extract raw parameters
        parts = [p.strip() for p in function_info.split("|")]
        result["raw_params"] = parts[1:] if len(parts) > 1 else []
    
    return result