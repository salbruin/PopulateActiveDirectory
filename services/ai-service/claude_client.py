"""
Claude API client for AI operations
"""
import sys
sys.path.insert(0, '/app')

from typing import Dict, List, Any, Optional
from datetime import datetime
import anthropic
from anthropic.types import Message
import json

from shared.logging import get_logger

logger = get_logger(__name__)


class ClaudeClient:
    """Client for interacting with Claude API"""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022", max_tokens: int = 4096):
        self.api_key = api_key
        self.model = model
        self.max_tokens = max_tokens
        self.client = anthropic.Anthropic(api_key=api_key)

    async def analyze(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
        max_tokens: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Analyze text using Claude and return structured results
        """
        try:
            # Build the full prompt with context
            full_prompt = prompt
            if context:
                context_str = f"\n\nAdditional Context:\n{json.dumps(context, indent=2)}"
                full_prompt = f"{prompt}{context_str}"

            start_time = datetime.now()

            # Call Claude API
            response: Message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or self.max_tokens,
                messages=[
                    {
                        "role": "user",
                        "content": full_prompt
                    }
                ]
            )

            end_time = datetime.now()
            processing_time = int((end_time - start_time).total_seconds() * 1000)

            # Extract content
            content = response.content[0].text if response.content else ""

            # Try to parse as JSON, fall back to plain text
            try:
                analysis = json.loads(content)
            except json.JSONDecodeError:
                # If not valid JSON, return as text in a structured format
                analysis = {
                    "summary": content,
                    "raw_response": content
                }

            result = {
                "analysis": analysis,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
                "processing_time": processing_time,
                "confidence": 0.85,  # Default confidence score
                "timestamp": datetime.now().isoformat()
            }

            logger.info(f"Claude analysis completed. Tokens used: {result['tokens_used']}")

            return result

        except anthropic.APIError as e:
            logger.error(f"Claude API error: {e}")
            raise Exception(f"Claude API error: {str(e)}")
        except Exception as e:
            logger.error(f"Claude analysis error: {e}")
            raise

    async def generate(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        Generate content using Claude
        """
        try:
            start_time = datetime.now()

            # Call Claude API
            response: Message = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or self.max_tokens,
                temperature=temperature,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            end_time = datetime.now()
            processing_time = int((end_time - start_time).total_seconds() * 1000)

            # Extract content
            content = response.content[0].text if response.content else ""

            result = {
                "content": content,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
                "processing_time": processing_time,
                "timestamp": datetime.now().isoformat()
            }

            logger.info(f"Claude generation completed. Tokens used: {result['tokens_used']}")

            return result

        except anthropic.APIError as e:
            logger.error(f"Claude API error: {e}")
            raise Exception(f"Claude API error: {str(e)}")
        except Exception as e:
            logger.error(f"Claude generation error: {e}")
            raise

    async def chat(
        self,
        message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        system_context: Optional[str] = None,
        case_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Chat with Claude using conversation history
        """
        try:
            # Build messages list
            messages = []

            # Add conversation history
            if conversation_history:
                for msg in conversation_history:
                    messages.append({
                        "role": msg.get("role", "user"),
                        "content": msg.get("content", "")
                    })

            # Add case context to the current message if provided
            current_message = message
            if case_context:
                context_str = f"\n\nCase Context:\n{json.dumps(case_context, indent=2)}"
                current_message = f"{message}{context_str}"

            # Add current message
            messages.append({
                "role": "user",
                "content": current_message
            })

            start_time = datetime.now()

            # Call Claude API
            response: Message = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_context or "You are a helpful AI assistant.",
                messages=messages
            )

            end_time = datetime.now()
            processing_time = int((end_time - start_time).total_seconds() * 1000)

            # Extract content
            content = response.content[0].text if response.content else ""

            result = {
                "message": content,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
                "processing_time": processing_time,
                "suggested_actions": [],  # Could be extracted from response
                "timestamp": datetime.now().isoformat()
            }

            logger.info(f"Claude chat completed. Tokens used: {result['tokens_used']}")

            return result

        except anthropic.APIError as e:
            logger.error(f"Claude API error: {e}")
            raise Exception(f"Claude API error: {str(e)}")
        except Exception as e:
            logger.error(f"Claude chat error: {e}")
            raise

    async def summarize(
        self,
        text: str,
        max_length: Optional[int] = None
    ) -> str:
        """
        Summarize text using Claude
        """
        try:
            prompt = f"""Please provide a concise summary of the following text.
{f'Keep it under {max_length} words.' if max_length else ''}

Text to summarize:
{text}

Summary:"""

            response = await self.generate(prompt, max_tokens=1024)
            return response["content"]

        except Exception as e:
            logger.error(f"Claude summarization error: {e}")
            raise

    async def extract_entities(
        self,
        text: str,
        entity_types: Optional[List[str]] = None
    ) -> Dict[str, List[str]]:
        """
        Extract named entities from text
        """
        try:
            entity_types_str = ", ".join(entity_types) if entity_types else "people, organizations, locations, dates, medical terms"

            prompt = f"""Extract the following types of entities from the text: {entity_types_str}

Text:
{text}

Return the results as JSON with entity types as keys and lists of found entities as values.
"""

            response = await self.analyze(prompt)
            return response["analysis"]

        except Exception as e:
            logger.error(f"Claude entity extraction error: {e}")
            raise

    async def classify(
        self,
        text: str,
        categories: List[str]
    ) -> Dict[str, Any]:
        """
        Classify text into categories
        """
        try:
            categories_str = ", ".join(categories)

            prompt = f"""Classify the following text into one of these categories: {categories_str}

Text:
{text}

Return your answer as JSON with:
- category: the selected category
- confidence: confidence score between 0 and 1
- reasoning: brief explanation of the classification
"""

            response = await self.analyze(prompt)
            return response["analysis"]

        except Exception as e:
            logger.error(f"Claude classification error: {e}")
            raise
