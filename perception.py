from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from memory import memory
import google.generativeai as genai
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=api_key)


class PerceptionSchema(BaseModel):
    """
    Data model for user perception with LLM integration and memory storage.
    """
    user_inputs: str
    user_memory: Optional[Any] = None
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, user_inputs: str, user_memory: Optional[memory] = None):
        super().__init__(user_inputs=user_inputs, user_memory=user_memory)
        if self.user_memory is None:
            self.user_memory = memory()
    
    def extract_facts_from_input(self) -> List[str]:
        """
        Step 1 & 2: Get user inputs and use LLM to extract important facts to store in memory.
        
        Returns:
            List of extracted facts
        """
        # Prompt LLM to extract facts
        prompt = f"""
        Extract all important facts, preferences, and key information from the following user input.
        Return each fact as a separate point.
        
        User Input: {self.user_inputs}
        
        Extract:
        - Personal information (name, age, preferences)
        - Interests and hobbies
        - Goals and motivations
        - Important statements or decisions
        - Any other relevant facts
        
        Return only the facts, one per line, without numbering or bullets.
        """
        
        try:
            model = genai.GenerativeModel("gemini-2.0-flash-exp")
            response = model.generate_content(prompt)
            facts_text = response.text.strip()
            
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
    
    def understand_user_perspective(self) -> str:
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
            model = genai.GenerativeModel("gemini-2.0-flash-exp")
            response = model.generate_content(prompt)
            perspective = response.text.strip()
            
            return perspective
        except Exception as e:
            print(f"Error understanding perspective: {e}")
            return "Unable to analyze perspective at this time."
    
    def percept(self) -> Dict[str, Any]:
        """
        Complete perception process: Extract facts, store in memory, and understand perspective.
        
        Returns:
            Dict containing extracted facts and user perspective
        """
        # Step 1 & 2: Extract facts and store in memory
        extracted_facts = self.extract_facts_from_input()
        
        # Step 3: Understand user perspective
        user_perspective = self.understand_user_perspective()
        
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
    
