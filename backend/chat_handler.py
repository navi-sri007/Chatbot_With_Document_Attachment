import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class ChatHandler:
    def __init__(self):
        # Get Groq API key (starts with gsk_)
        self.api_key = os.getenv('GROQ_API_KEY')
        
        # Store conversation history for each session
        self.conversations = {}  # session_id -> list of messages
        self.current_documents = {}  # session_id -> document_text
        
        if self.api_key:
            # Groq uses OpenAI-compatible API
            self.client = OpenAI(
                api_key=self.api_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=60.0
            )
            self.use_groq = True
            self.model = os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')
            print(f"✓ Groq API initialized with model: {self.model}")
        else:
            self.use_groq = False
            print("Warning: GROQ_API_KEY not found. Using mock responses.")
            print("Get your free API key from: https://console.groq.com")
    
    def get_session_key(self, session_id):
        """Ensure session exists in conversations dict"""
        if session_id not in self.conversations:
            self.conversations[session_id] = []
        return session_id
    
    def get_response(self, user_message, session_id="default_session"):
        """Handle general chat questions with conversation context"""
        
        # Initialize session
        session_id = self.get_session_key(session_id)
        
        # Add user message to history
        self.conversations[session_id].append({
            "role": "user",
            "content": user_message
        })
        
        # Check if session has an uploaded document
        has_document = session_id in self.current_documents and self.current_documents[session_id]
        
        if self.use_groq:
            try:
                # Prepare messages with conversation history
                messages = [
                    {"role": "system", "content": f"""You are a helpful assistant with conversation memory.
                    
Current context:
- Has uploaded document: {has_document}
- Conversation history length: {len(self.conversations[session_id])} messages

Important rules:
1. Remember previous messages in this conversation
2. You can refer back to earlier topics
3. If user asks about a document, remind them to upload one if none exists
4. Be conversational and natural
5. Keep track of what you've already explained"""}
                ]
                
                # Add last 10 messages for context (to manage token usage)
                context_messages = self.conversations[session_id][-10:]
                messages.extend(context_messages)
                
                #model settings
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=1500,
                    temperature=0.7
                )
                
                bot_response = response.choices[0].message.content
                
                # Add bot response to history
                self.conversations[session_id].append({
                    "role": "assistant",
                    "content": bot_response
                })
                
                return bot_response
                
            except Exception as e:
                error_msg = f"Groq API Error: {str(e)}"
                self.conversations[session_id].append({
                    "role": "assistant",
                    "content": error_msg
                })
                return error_msg
        else:
            return self.get_mock_response(user_message, session_id)
    
    def answer_from_document(self, document_text, question, session_id="default_session"):
        """Extract answer from document text with conversation memory"""
        
        # Initialize session
        session_id = self.get_session_key(session_id)
        
        # Store the document for this session
        self.current_documents[session_id] = document_text
        
        # Add user question to history
        self.conversations[session_id].append({
            "role": "user",
            "content": f"[Question about uploaded document]: {question}"
        })
        
        if not document_text or document_text.startswith("Error"):
            error_response = f"Error with document: {document_text}"
            self.conversations[session_id].append({
                "role": "assistant",
                "content": error_response
            })
            return error_response
        
        if self.use_groq:
            try:
                # Truncate document if too long (Groq has context limits)
                if len(document_text) > 40000:
                    document_text = document_text[:40000] + "...(truncated)"
                
                # Prepare prompt with conversation context
                prompt = f"""Based on the document below, answer the user's question.

DOCUMENT:
{document_text}

PREVIOUS CONVERSATION CONTEXT:
This is question #{len([m for m in self.conversations[session_id] if m['role'] == 'user'])} in our conversation.
Previous topics discussed: {', '.join([m['content'][:50] for m in self.conversations[session_id][-6:-1] if m['role'] == 'user']) if len(self.conversations[session_id]) > 1 else 'None'}

USER'S QUESTION: {question}

IMPORTANT:
1. Answer ONLY based on the document
2. If the answer isn't in the document, say so clearly
3. Be concise but thorough
4. If asked to elaborate, provide more details from the document
5. Answer in points

ANSWER:"""

                messages = [
                    {"role": "system", "content": "You are a document analysis assistant. Answer questions based strictly on the provided document."},
                    {"role": "user", "content": prompt}
                ]
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=1500,
                    temperature=0.3
                )
                
                bot_response = response.choices[0].message.content
                
                # Add bot response to history
                self.conversations[session_id].append({
                    "role": "assistant",
                    "content": f"[Document answer]: {bot_response}"
                })
                
                return bot_response
                
            except Exception as e:
                error_msg = f"Error answering from document: {str(e)}"
                self.conversations[session_id].append({
                    "role": "assistant",
                    "content": error_msg
                })
                return error_msg
        else:
            return self.get_mock_doc_response(document_text, question, session_id)
    
    def get_conversation_history(self, session_id="default_session"):
        """Retrieve full conversation history"""
        if session_id in self.conversations:
            return self.conversations[session_id]
        return []
    
    def clear_conversation(self, session_id="default_session"):
        """Clear conversation history and document for a session"""
        if session_id in self.conversations:
            self.conversations[session_id] = []
        if session_id in self.current_documents:
            del self.current_documents[session_id]
        return "Conversation history cleared."
    
    def get_mock_response(self, message, session_id="default_session"):
        """Mock response for when Groq API is not available"""
        has_doc = session_id in self.current_documents and self.current_documents[session_id]
        conv_length = len(self.conversations.get(session_id, []))
        
        mock_responses = [
            f"[MOCK MODE] You said: '{message}'",
            f"Conversation history length: {conv_length} messages",
            f"Document uploaded: {has_doc}",
            "To enable AI responses, add GROQ_API_KEY to .env file",
        ]
        
        response = "\n".join(mock_responses)
        
        # Store in history even for mock mode
        if session_id in self.conversations:
            self.conversations[session_id].append({
                "role": "assistant",
                "content": response
            })
        
        return response
    
    def get_mock_doc_response(self, doc_text, question, session_id="default_session"):
        """Mock document response for when Groq API is not available"""
        response = f"📄 Document uploaded ({len(doc_text)} chars)\nQuestion: '{question}'\n\nAdd GROQ_API_KEY to .env for document Q&A!"
      
        # Store in history
        if session_id in self.conversations:
            self.conversations[session_id].append({
                "role": "assistant",
                "content": response
            })
        
        return response
    
