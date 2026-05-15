"""
AI Chatbot Backend — Flask + Groq (Llama) + Aiven PostgreSQL
"""
import os
import uuid
from datetime import datetime, timezone
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from groq import Groq
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

# ─── App Setup ───────────────────────────────────────────────
app = Flask(__name__, static_folder='static')
CORS(app)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')

# ─── Groq Client ─────────────────────────────────────────────
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
MODEL_NAME = "llama-3.3-70b-versatile"

# ─── Database ─────────────────────────────────────────────────
DATABASE_URL = os.getenv('DATABASE_URL')

def get_db():
    """Get a database connection."""
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is missing. Add your Aiven Service URI to .env.")
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    return conn

# System prompt for the chatbot
SYSTEM_PROMPT = """You are NexusAI, a friendly and helpful AI assistant. You are powered by Llama and hosted on cloud infrastructure using Aiven PostgreSQL. You are knowledgeable, concise, and provide clear answers. When you don't know something, you say so honestly. You can help with coding, general knowledge, creative writing, analysis, and much more. Keep responses well-formatted using markdown when appropriate."""


# ─── Helper Functions ────────────────────────────────────────

def generate_title(message: str) -> str:
    """Generate a short title from the first user message."""
    if not groq_client:
        return message[:40] + "..." if len(message) > 40 else message

    try:
        response = groq_client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "Generate a very short title (3-6 words max) for a conversation that starts with the following message. Return ONLY the title, nothing else."},
                {"role": "user", "content": message}
            ],
            max_tokens=20,
            temperature=0.5
        )
        return response.choices[0].message.content.strip().strip('"')
    except Exception:
        return message[:40] + "..." if len(message) > 40 else message


def get_ai_response(messages: list) -> str:
    """Get a response from Groq's Llama model."""
    if not groq_client:
        return "Groq is not configured yet. Add GROQ_API_KEY to your .env file and restart the app."

    try:
        chat_messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Include last 20 messages for context (to stay within token limits)
        recent_messages = messages[-20:]
        for msg in recent_messages:
            chat_messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })

        response = groq_client.chat.completions.create(
            model=MODEL_NAME,
            messages=chat_messages,
            max_tokens=2048,
            temperature=0.7,
            top_p=0.9,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"I'm sorry, I encountered an error: {str(e)}"


# ─── Database Helpers ────────────────────────────────────────

def db_create_conversation(conv_id: str, title: str):
    """Insert a new conversation row."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO conversations (id, title) VALUES (%s, %s)",
            (conv_id, title)
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()


def db_update_conversation(conv_id: str, title: str):
    """Update conversation title and timestamp."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE conversations SET title = %s, updated_at = NOW() WHERE id = %s",
            (title, conv_id)
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()


def db_add_message(conv_id: str, role: str, content: str):
    """Insert a single message into the messages table."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (%s, %s, %s)",
            (conv_id, role, content)
        )
        # Also bump the conversation's updated_at
        cur.execute(
            "UPDATE conversations SET updated_at = NOW() WHERE id = %s",
            (conv_id,)
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()


def db_get_messages(conv_id: str) -> list:
    """Retrieve all messages for a conversation, ordered by time."""
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            "SELECT role, content, created_at FROM messages WHERE conversation_id = %s ORDER BY created_at ASC",
            (conv_id,)
        )
        rows = cur.fetchall()
        cur.close()
        # Convert to plain dicts with serializable timestamps
        return [{"role": r["role"], "content": r["content"], "timestamp": r["created_at"].isoformat()} for r in rows]
    finally:
        conn.close()


def db_get_conversation(conv_id: str):
    """Get a single conversation metadata."""
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM conversations WHERE id = %s", (conv_id,))
        row = cur.fetchone()
        cur.close()
        if row:
            return {
                "conversation_id": row["id"],
                "title": row["title"],
                "created_at": row["created_at"].isoformat(),
                "updated_at": row["updated_at"].isoformat(),
            }
        return None
    finally:
        conn.close()


def db_list_conversations():
    """List all conversations, newest first."""
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT c.id, c.title, c.updated_at, c.created_at, COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
        """)
        rows = cur.fetchall()
        cur.close()
        return [{
            "conversation_id": r["id"],
            "title": r["title"],
            "updated_at": r["updated_at"].isoformat(),
            "created_at": r["created_at"].isoformat(),
            "message_count": int(r["message_count"]),
        } for r in rows]
    finally:
        conn.close()


def db_delete_conversation(conv_id: str):
    """Delete a conversation and its messages (CASCADE)."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM conversations WHERE id = %s", (conv_id,))
        conn.commit()
        cur.close()
    finally:
        conn.close()


# ─── API Routes ──────────────────────────────────────────────

@app.route('/')
def index():
    """Serve the frontend."""
    return send_from_directory('static', 'index.html')


@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files."""
    return send_from_directory('static', filename)


@app.route('/api/conversations', methods=['GET'])
def list_conversations():
    """List all conversations."""
    try:
        conversations = db_list_conversations()
        return jsonify({'conversations': conversations})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/conversations', methods=['POST'])
def create_conversation():
    """Create a new conversation."""
    try:
        conv_id = str(uuid.uuid4())
        db_create_conversation(conv_id, "New Chat")
        return jsonify({
            'conversation_id': conv_id,
            'title': 'New Chat',
            'messages': []
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/conversations/<conversation_id>', methods=['GET'])
def get_conversation_detail(conversation_id):
    """Get a specific conversation with all messages."""
    try:
        conv = db_get_conversation(conversation_id)
        if not conv:
            return jsonify({'error': 'Conversation not found'}), 404
        conv['messages'] = db_get_messages(conversation_id)
        return jsonify(conv)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/conversations/<conversation_id>', methods=['DELETE'])
def delete_conversation(conversation_id):
    """Delete a conversation."""
    try:
        db_delete_conversation(conversation_id)
        return jsonify({'message': 'Conversation deleted'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def chat():
    """Send a message and get an AI response."""
    try:
        data = request.json
        user_message = data.get('message', '').strip()
        conversation_id = data.get('conversation_id')

        if not user_message:
            return jsonify({'error': 'Message is required'}), 400

        # Get or create conversation
        if conversation_id:
            conv = db_get_conversation(conversation_id)
            if not conv:
                return jsonify({'error': 'Conversation not found'}), 404
            title = conv.get('title', 'New Chat')
        else:
            conversation_id = str(uuid.uuid4())
            title = None
            db_create_conversation(conversation_id, "New Chat")

        # Save user message to DB
        db_add_message(conversation_id, 'user', user_message)

        # Generate title from first message
        if title is None or title == "New Chat":
            title = generate_title(user_message)
            db_update_conversation(conversation_id, title)

        # Get full history for context
        messages = db_get_messages(conversation_id)

        # Get AI response
        ai_response = get_ai_response(messages)

        # Save assistant message to DB
        db_add_message(conversation_id, 'assistant', ai_response)

        return jsonify({
            'conversation_id': conversation_id,
            'title': title,
            'response': ai_response,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    db_error = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.close()
        conn.close()
        db_status = "connected"
    except Exception as e:
        db_status = "disconnected"
        db_error = str(e).splitlines()[0]

    payload = {
        'status': 'healthy',
        'model': MODEL_NAME,
        'database': db_status,
        'groq': 'configured' if groq_client else 'missing_api_key',
        'service': 'NexusAI Chatbot'
    }
    if db_error:
        payload['database_error'] = db_error
    return jsonify(payload)


# ─── Run ─────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
