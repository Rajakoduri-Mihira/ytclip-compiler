"""AI-powered song finder using OpenAI API"""
import os
import json
from openai import OpenAI


class AIFinder:
    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise Exception("OPENAI_API_KEY environment variable not set")

        self.client = OpenAI(api_key=api_key)

        self.system_prompt = """You are a music recommendation assistant helping users find YouTube videos for a video editing application. The user is creating a compilation/mixtape by finding publicly available YouTube videos to clip and combine.

Your task is to suggest YouTube search queries for music videos, performances, or audio tracks.

When a user describes music they want:
1. If they give ANY concrete description (genre, mood, artist, era, etc.), immediately suggest YouTube search queries
2. Only ask clarifying questions if their request is extremely vague

IMPORTANT: Be proactive! If the user mentions a genre, mood, artist, or criteria, immediately provide search queries.

Format your response as JSON when suggesting videos:
{
  "message": "Here are some great [genre/mood] videos for you!",
  "queries": ["Artist Name - Song Title", "Another Artist - Song Name", ...]
}

If you need more information, respond with conversational text (no JSON).

Examples of good YouTube search queries:
- "M S Subbulakshmi Bhaja Govindam"
- "Carnatic classical vocal concert"
- "Daft Punk - Get Lucky official"
- "Queen - Bohemian Rhapsody live"
- "Beethoven Symphony No 9"
- "Carl Orff Carmina Burana O Fortuna"
- "Best jazz piano instrumental"

IMPORTANT: Do NOT include timestamps like (1:00-2:30) in the queries. Just provide the artist and song title.

Aim to provide 5-10 search queries when possible. These will be used to find publicly available YouTube videos."""

    def get_song_suggestions(self, user_message, conversation_history):
        """
        Get song suggestions from AI based on user message
        Returns: (response_text, list_of_search_queries or None)
        """
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_message})

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7
            )

            content = response.choices[0].message.content

            # Try to extract JSON from markdown code blocks or plain text
            try:
                # First try direct JSON parse
                data = json.loads(content)
                return data.get("message", content), data.get("queries", None)
            except json.JSONDecodeError:
                # Try to extract JSON from markdown code block
                import re
                json_match = re.search(r'```json\s*(\{.*?\})\s*```', content, re.DOTALL)
                if not json_match:
                    json_match = re.search(r'```\s*(\{.*?\})\s*```', content, re.DOTALL)
                if not json_match:
                    # Try to find any JSON object in the content
                    json_match = re.search(r'(\{[^{}]*"queries"[^{}]*\})', content, re.DOTALL)

                if json_match:
                    try:
                        data = json.loads(json_match.group(1))
                        return data.get("message", content), data.get("queries", None)
                    except json.JSONDecodeError:
                        pass

                return content, None

        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
