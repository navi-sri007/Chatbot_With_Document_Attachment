from flask import Flask, request, jsonify
from flask_cors import CORS
from chat_handler import ChatHandler
from document_processor import DocumentProcessor
import os

app = Flask(__name__)
CORS(app, supports_credentials=True, origins=['http://localhost:8000', 'http://127.0.0.1:8000'])

# Configure upload folder
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize handlers
chat_handler = ChatHandler()
doc_processor = DocumentProcessor()

def get_session_id():
    """Get session ID from request headers"""
    session_id = request.headers.get('X-Session-ID')
    if not session_id:
        # Fallback to generating one (but frontend should always send one)
        session_id = request.headers.get('X-Session-ID', 'fallback_session')
        print(f"⚠️ No session ID in headers, using: {session_id}")
    else:
        print(f"✓ Session ID received: {session_id}")
    return session_id

@app.route('/api/chat', methods=['POST'])
def chat():
    """Endpoint for general chat questions"""
    data = request.json
    user_message = data.get('message', '')
    session_id = get_session_id()
    
    if not user_message:
        return jsonify({'error': 'No message provided'}), 400
    
    print(f"💬 Chat request - Session: {session_id}, Message: {user_message[:50]}...")
    
    response = chat_handler.get_response(user_message, session_id)
    
    return jsonify({
        'response': response,
        'session_id': session_id
    })

@app.route('/api/upload', methods=['POST'])
def upload_document():
    """Endpoint for uploading documents"""
    session_id = get_session_id()
    print(f"📄 Upload request - Session: {session_id}")
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    question = request.form.get('question', '')
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Save file temporarily
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)
    
    print(f"📁 File saved: {filepath}")
    
    # Extract text from document
    doc_text = doc_processor.extract_text(filepath)
    print(f"📝 Text extracted: {len(doc_text)} characters")
    
    # If user asked a question about the document
    if question:
        answer = chat_handler.answer_from_document(doc_text, question, session_id)
        response_data = {
            'message': f"Based on your document '{file.filename}':",
            'answer': answer,
            'document_text': doc_text[:500],
            'session_id': session_id
        }
    else:
        response_data = {
            'message': f"Document '{file.filename}' uploaded successfully!",
            'document_text': doc_text[:500],
            'session_id': session_id
        }
    
    # Clean up
    os.remove(filepath)
    print(f"🗑️ Temporary file deleted: {filepath}")
    
    return jsonify(response_data)

@app.route('/api/session-info', methods=['GET'])
def session_info():
    """Debug endpoint to check session status"""
    session_id = get_session_id()
    history = chat_handler.get_conversation_history(session_id)
    has_doc = chat_handler.load_document(session_id) is not None
    
    return jsonify({
        'session_id': session_id,
        'conversation_length': len(history),
        'has_document': has_doc,
        'last_messages': history[-3:] if history else []
    })

if __name__ == '__main__':
    print("🚀 Server starting on http://localhost:5000")
    print("📝 Session tracking enabled")
    app.run(debug=True, port=5000)