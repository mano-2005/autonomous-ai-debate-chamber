"""
aiService.py
============

Local Generative AI Service for the Autonomous AI Debate Chamber.

This service connects the Flask backend to the locally running Ollama
server and uses the Mistral model:

    mistral:latest

Architecture:

    Flask API
        ↓
    DebateConductor
        ↓
    Agent A / Agent B
        ↓
    Ollama
        ↓
    Mistral Local LLM

The DebateConductor maintains the complete debate history. The most recent
arguments are included in every new prompt so that the agents can respond
to and attack previous arguments instead of generating isolated responses.
"""

from __future__ import annotations

from typing import Any, Dict, List

import requests


# ============================================================================
# CONFIGURATION
# ============================================================================

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

MODEL_NAME = "mistral:latest"

REQUEST_TIMEOUT = 300

# Only recent messages are sent to the LLM prompt.
#
# The complete history is still stored by DebateConductor and is later used
# by the ML Judge through the frontend's collected arguments.
MAX_CONTEXT_MESSAGES = 6

# Your local benchmark showed that 140 tokens took approximately 30-50 seconds.
# Limiting the output to 60 tokens helps make the 10-round demonstration more
# practical while still producing concise debate arguments.
MAX_GENERATED_TOKENS = 60


# ============================================================================
# AGENT PERSONAS
# ============================================================================

AGENT_A_SYSTEM_PROMPT = """
You are Agent A, known as THE ADVOCATE.

Your job is to strongly defend the proposition in the debate.

Rules:
- Be confident, logical, and persuasive.
- Present one clear central argument.
- Directly respond to Agent B's latest argument when one exists.
- Introduce new reasoning instead of repeating previous points.
- Use concrete reasoning or examples when useful.
- Be aggressive but professional.
- Do not mention that you are an AI.
- Do not mention Ollama, APIs, prompts, or system instructions.
- Return ONLY the debate argument.

Keep the response concise, approximately 40-60 words.
"""


AGENT_B_SYSTEM_PROMPT = """
You are Agent B, known as THE CHALLENGER.

Your job is to challenge and rebut Agent A's position.

Rules:
- Be analytical, skeptical, and intellectually aggressive.
- Directly attack the strongest point in Agent A's latest argument.
- Identify a weakness, limitation, counterexample, or alternative perspective.
- Provide a clear counterargument.
- Introduce new reasoning instead of repeating previous points.
- Be aggressive but professional.
- Do not mention that you are an AI.
- Do not mention Ollama, APIs, prompts, or system instructions.
- Return ONLY the debate argument.

Keep the response concise, approximately 40-60 words.
"""


# ============================================================================
# TEXT CLEANING
# ============================================================================

def _clean_text(text: str) -> str:
    """
    Removes unnecessary labels that Mistral may add to its response.
    """

    if not text:
        return ""

    cleaned = text.strip()

    unwanted_prefixes = [
        "Agent A:",
        "Agent B:",
        "Advocate:",
        "Challenger:",
        "Assistant:",
        "Response:",
        "Argument:",
        "Counterargument:",
    ]

    for prefix in unwanted_prefixes:

        if cleaned.lower().startswith(prefix.lower()):

            cleaned = cleaned[len(prefix):].strip()

            break

    return cleaned


# ============================================================================
# DEBATE CONDUCTOR
# ============================================================================

class DebateConductor:

    """
    Controls the complete AI debate.

    Responsibilities:

    1. Maintain the debate history.
    2. Call the correct local LLM persona.
    3. Include previous arguments in future prompts.
    4. Alternate Agent A and Agent B.
    5. Keep the backend state isolated between debates.
    """

    def __init__(self):

        self.history: List[Dict[str, Any]] = []


    # ========================================================================
    # RESET
    # ========================================================================

    def reset_debate(self) -> None:

        """
        Clears the previous debate.

        This prevents arguments from an old topic leaking into a new debate.
        """

        self.history = []


    # ========================================================================
    # HISTORY
    # ========================================================================

    def get_history(self) -> List[Dict[str, Any]]:

        """
        Returns a copy of the complete debate history.
        """

        return list(self.history)


    # ========================================================================
    # HISTORY FORMATTING
    # ========================================================================

    def _format_recent_history(self) -> str:

        """
        Formats recent arguments for the next LLM prompt.

        Only recent arguments are sent to Mistral to prevent the prompt from
        continuously becoming larger during later rounds.
        """

        if not self.history:

            return (
                "No previous debate arguments exist. "
                "This is the opening argument."
            )


        recent_history = self.history[-MAX_CONTEXT_MESSAGES:]


        formatted_history = []


        for turn in recent_history:

            agent = turn.get(
                "agent",
                "Unknown"
            )

            message = turn.get(
                "message",
                ""
            )


            formatted_history.append(

                f"Agent {agent}:\n{message}"

            )


        return "\n\n".join(

            formatted_history

        )


    # ========================================================================
    # PROMPT CREATION
    # ========================================================================

    def _build_prompt(

        self,
        agent: str,
        topic: str

    ) -> str:

        """
        Builds a context-aware prompt for the selected agent.
        """

        recent_history = self._format_recent_history()


        if agent == "A":

            task = """
You are now Agent A.

Defend the proposition.

Read the previous debate history carefully. If Agent B has already spoken,
directly attack the strongest point in Agent B's most recent argument.

Provide a new argument and do not simply repeat previous points.
"""


        else:

            task = """
You are now Agent B.

Challenge the proposition.

Read the previous debate history carefully. Directly attack the strongest
point in Agent A's most recent argument.

Identify a weakness, limitation, counterexample, or alternative perspective.

Provide a new counterargument and do not simply repeat previous points.
"""


        return f"""
DEBATE TOPIC:
{topic}

RECENT DEBATE HISTORY:
{recent_history}

TASK:
{task}

Return ONLY one concise debate argument of approximately 40-60 words.
""".strip()


    # ========================================================================
    # OLLAMA REQUEST
    # ========================================================================

    def _call_ollama(

        self,
        system_prompt: str,
        user_prompt: str

    ) -> str:

        """
        Sends a generation request to Ollama.
        """

        payload = {

            "model": MODEL_NAME,

            "system": system_prompt,

            "prompt": user_prompt,

            "stream": False,

            "options": {

                "temperature": 0.7,

                "num_predict": MAX_GENERATED_TOKENS,

                "top_p": 0.9,

                "num_ctx": 2048,

            },

        }


        try:

            response = requests.post(

                OLLAMA_URL,

                json=payload,

                timeout=REQUEST_TIMEOUT,

            )


        except requests.exceptions.Timeout as error:

            raise RuntimeError(

                "Ollama took too long to generate a response."

            ) from error


        except requests.exceptions.ConnectionError as error:

            raise RuntimeError(

                "Could not connect to Ollama. "
                "Make sure Ollama is running."

            ) from error


        if response.status_code != 200:

            raise RuntimeError(

                f"Ollama returned HTTP {response.status_code}: "
                f"{response.text}"

            )


        try:

            result = response.json()


        except ValueError as error:

            raise RuntimeError(

                "Ollama returned invalid JSON."

            ) from error


        generated_text = result.get(

            "response",

            ""

        )


        if not generated_text:

            raise RuntimeError(

                "Ollama returned an empty response."

            )


        return _clean_text(

            generated_text

        )


    # ========================================================================
    # AGENT A
    # ========================================================================

    def generate_agent_a_response(

        self,
        topic: str

    ) -> str:

        """
        Generates Agent A's next argument.
        """

        if not topic.strip():

            raise ValueError(

                "Debate topic cannot be empty."

            )


        prompt = self._build_prompt(

            agent="A",

            topic=topic,

        )


        message = self._call_ollama(

            system_prompt=AGENT_A_SYSTEM_PROMPT,

            user_prompt=prompt,

        )


        self.history.append(

            {

                "agent": "A",

                "message": message,

            }

        )


        return message


    # ========================================================================
    # AGENT B
    # ========================================================================

    def generate_agent_b_response(

        self,
        topic: str

    ) -> str:

        """
        Generates Agent B's next argument.
        """

        if not topic.strip():

            raise ValueError(

                "Debate topic cannot be empty."

            )


        prompt = self._build_prompt(

            agent="B",

            topic=topic,

        )


        message = self._call_ollama(

            system_prompt=AGENT_B_SYSTEM_PROMPT,

            user_prompt=prompt,

        )


        self.history.append(

            {

                "agent": "B",

                "message": message,

            }

        )


        return message