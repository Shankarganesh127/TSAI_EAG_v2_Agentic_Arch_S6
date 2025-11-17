from pydantic import BaseModel
from typing import List, Optional, Any, Dict
from memory import memory
from prompting import generate_with_timeout


class PerceptionSchema(BaseModel):
    """
    Data model for user perception with LLM integration and memory storage.
    """
    user_inputs: str
    llm_prompt: Optional[str] = None  # The question/prompt asked by LLM
    llm_response: Optional[str] = None  # The full LLM response before user input
    user_memory: Optional[Any] = None
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, user_inputs: str, llm_prompt: Optional[str] = None, 
                 llm_response: Optional[str] = None, user_memory: Optional[memory] = None):
        super().__init__(user_inputs=user_inputs, llm_prompt=llm_prompt, 
                        llm_response=llm_response, user_memory=user_memory)
        if self.user_memory is None:
            self.user_memory = memory()
    
    async def extract_facts_from_input(self) -> List[str]:
        """
        Step 1 & 2: Get user inputs and use LLM to extract important facts to store in memory.
        
        Returns:
            List of extracted facts
        """
        # Build context with LLM prompt and response
        context = ""
        if self.llm_prompt:
            context += f"\n\nQuestion Asked: {self.llm_prompt}"
        if self.llm_response:
            context += f"\n\nTeacher's Response: {self.llm_response}"
        
        # Prompt LLM to extract facts with full context
        prompt = f"""
        Extract all important facts, preferences, and key information from the following conversation context.
        Return each fact as a separate point.
        {context}
        
        User's Answer: {self.user_inputs}
        
        Extract:
        - Personal information (name, age, preferences)
        - Interests and hobbies
        - Goals and motivations
        - Learning topic selected by the user
        - Understanding level or difficulties mentioned
        - Questions or clarifications requested
        - Important statements or decisions
        - Any other relevant facts related to the learning context
        
        Return only the facts, one per line, without numbering or bullets.
        """
        
        try:
            perception_details = await generate_with_timeout(prompt)
            facts_text = perception_details.strip()
            
            # Split into individual facts
            facts = [fact.strip() for fact in facts_text.split('\n') if fact.strip()]
            
            # Store each fact in memory
            for fact in facts:
                if fact and len(fact) > 3:  # Skip very short facts
                    self.user_memory.store(fact)
            
            return facts
        except Exception as e:
            print(f"Error extracting facts: {e}")
            return []
    
    async def understand_user_perspective(self) -> str:
        """
        Step 3: Query LLM to understand user's perspective based on facts and inputs.
        
        Returns:
            Understanding of user's perspective
        """
        # Get all stored facts from memory
        stored_facts = self.user_memory.recall()
        facts_context = "\n".join(stored_facts) if stored_facts else "No previous facts stored."
        
        # Prompt LLM to understand perspective
        prompt = f"""
        Based on the user's stored facts and current input, provide an understanding of their perspective.
        
        === STORED FACTS FROM MEMORY ===
        {facts_context}
        
        === CURRENT USER INPUT ===
        {self.user_inputs}
        
        === TASK ===
        Analyze and provide:
        1. User's current perspective and mindset
        2. Their interests and motivations
        3. Their learning style or preferences (if apparent)
        4. How to best communicate with them
        5. Any concerns or goals they have expressed
        
        Provide a concise but insightful analysis of the user's perspective.
        """
        
        try:
            perspective = await generate_with_timeout(prompt)
            return perspective
        except Exception as e:
            print(f"Error understanding perspective: {e}")
            return "Unable to analyze perspective at this time."
    
    async def percept(self) -> Dict[str, Any]:
        """
        Complete perception process: Extract facts, store in memory, and understand perspective.
        
        Returns:
            Dict containing extracted facts and user perspective
        """
        # Step 1 & 2: Extract facts and store in memory
        extracted_facts = await self.extract_facts_from_input()
        
        # Step 3: Understand user perspective
        user_perspective = await self.understand_user_perspective()
        
        return {
            "user_input": self.user_inputs,
            "extracted_facts": extracted_facts,
            "user_perspective": user_perspective,
            "total_facts_in_memory": len(self.user_memory.recall())
        }
    
    def get_stored_facts(self) -> List[str]:
        """
        Retrieve all facts stored in memory.
        
        Returns:
            List of all stored facts
        """
        return self.user_memory.recall()
    
