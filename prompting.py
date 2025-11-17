import os
from dotenv import load_dotenv
from openai import OpenAI
import asyncio

# Load environment variables from .env file
load_dotenv()


SERVER_URL = os.getenv("LOCAL_HOST")  # Replace with your server URL
API_KEY = os.getenv("LOCAL_OLLAMA_API_KEY")
MODEL = "gpt-oss:20b"  # Replace with your desired model

# Point to your Open WebUI instance
client = OpenAI(
    base_url=f"{SERVER_URL}api",
    api_key=API_KEY,
)

async def generate_with_timeout(prompt, timeout=1000, max_retries=3):
    """
    Generate LLM response with timeout and retry logic.
    
    Args:
        prompt: The prompt to send to the LLM
        timeout: Timeout in seconds
        max_retries: Maximum number of retry attempts
        
    Returns:
        str: LLM response text
        
    Raises:
        Exception: If all retries fail
    """
    for attempt in range(max_retries):
        try:
            loop = asyncio.get_event_loop()
            print(f"Attempt {attempt + 1}/{max_retries}: Sending prompt to LLM...")
            
            response = await asyncio.wait_for(
                loop.run_in_executor(
                    None, lambda: client.chat.completions.create(
                        model=MODEL,
                        messages=[{"role": "user", "content": prompt}],
                    )
                ),
                timeout=timeout
            )
            
            # Check if response is valid
            if response is None:
                print(f"Attempt {attempt + 1}: Received None response from API")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    continue
                else:
                    raise Exception("API returned None after all retries")
            
            # Check if response has the expected structure
            if not hasattr(response, 'choices') or not response.choices:
                print(f"Attempt {attempt + 1}: Response missing 'choices' attribute")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                else:
                    raise Exception("API response missing 'choices' attribute")
                
            #print(response)
            response_text = response.choices[0].message.content
            print(f"LLM Response received: {response_text[:100]}...")
            return response_text
            
        except asyncio.TimeoutError:
            print(f"Attempt {attempt + 1}: Timeout after {timeout} seconds")
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
            else:
                raise Exception(f"Request timed out after {max_retries} attempts")
                
        except Exception as e:
            print(f"Attempt {attempt + 1}: Error - {str(e)}")
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
            else:
                raise Exception(f"Failed after {max_retries} attempts: {str(e)}")