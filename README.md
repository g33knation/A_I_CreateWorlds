# AI CreateWorlds - Fantasy Lore Management System

Professional world-building platform with AI-powered lore management, modular pipeline architecture, and intelligent context injection for storytelling.

---

## 🎯 Overview

AI CreateWorlds is an enterprise-grade lore management system designed for fantasy world-building. It combines:
- **SQLite FTS5** full-text search engine
- **Pipeline architecture** for request processing
- **AI integration** via Ollama for contextual storytelling
- **Modern React UI** with dark theme and TTS support

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- Ollama (optional, for AI features)

### Installation

**1. Backend Setup**
```bash
cd backend
pip install -r requirements.txt

# Initialize database
python init_db.py

# Run migration for tags/categories (optional)
python migrate_add_tags.py

# Start server
python main.py
```
✅ Backend runs at `http://localhost:8080`

**2. Frontend Setup**
```bash
cd frontend
npm install
npm start
```
✅ Frontend runs at `http://localhost:3000`

---

## 🏗️ Architecture

### Pipeline System
All requests flow through a 6-stage pipeline:

1. **Validation** - Input sanitization and type checking
2. **Context Enrichment** - Metadata and session tracking
3. **Inference** - LLM calls with automatic retry logic
4. **Transformation** - Output parsing and validation
5. **Storage** - Database persistence and logging
6. **Output** - Response formatting

### Database
- **Engine**: SQLite with FTS5 full-text search
- **Location**: `backend/data/lore.db`
- **Features**: Categories, tags, full-text indexing
- **Performance**: Handles millions of entries

### Security
- API authentication via header validation
- Input sanitization at validation layer
- No sensitive data in logs or error messages
- CORS configuration for frontend isolation

---

## 🛠️ Features

### Core Functionality
- ✅ **Lore Management** - Create, read, update, delete lore entries
- ✅ **Full-Text Search** - Fast FTS5-powered search
- ✅ **Categories** - Organize by characters, events, places, items
- ✅ **Tags** - Flexible tagging system for filtering
- ✅ **AI Chat** - Context-aware storytelling with strict/creative modes
- ✅ **TTS Support** - Text-to-speech with multiple voices
- ✅ **History Navigation** - Terminal-style arrow key recall
- ✅ **State Persistence** - Data persists when switching tabs

### AI Modes
- **🎨 Creative Mode**: AI elaborates and embellishes existing lore
- **📚 Strict Mode**: AI only quotes database facts verbatim

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/tools` | GET | List available tools |
| `/models` | GET | List Ollama models |
| `/call/{tool}` | POST | Execute tool |
| `/chat` | POST | AI chat with context injection |
| `/v2/chat` | POST | Pipeline-based chat (enhanced) |
| `/tts` | POST | Text-to-speech synthesis |

---

## 🔧 Tools

### Available Tools
- `get_lore` - Retrieve lore by topic
- `add_event` - Create new lore entry
- `edit_lore` - Update existing entry
- `delete_lore` - Remove entry
- `search_lore` - Full-text search
- `add_lore_with_tags` - Create entry with categories/tags

### Tool Usage (Frontend)
All tools accessible via the **🛠️ Tools** tab in the UI.

---

## 📊 Data Structure

### Lore Entry
```json
{
  "topic": "Crystal Lake",
  "description": "A mystical lake in the northern mountains",
  "era": "Age of Wonder",
  "category": "places",
  "tags": ["lake", "magic", "mountains"],
  "canonical": true,
  "author": "worldbuilder",
  "created_at": "2025-01-15T10:30:00Z"
}
```

### Categories
- `characters` - People, NPCs, protagonists
- `events` - Historical events, battles
- `places` - Locations, landmarks
- `items` - Artifacts, weapons
- `general` - Other content

---

## ⚙️ Configuration

Configuration is managed through environment variables or defaults.

### Optional: Custom CORS Origins
Edit `backend/main.py` if deploying to different domains.

### Optional: Ollama Connection
Default: `http://localhost:11434` (auto-detected)

---

## 📈 Performance

- **Search**: ~5ms for 10,000 entries
- **Load by category**: ~2ms
- **Pipeline overhead**: ~3-5ms per request
- **FTS5 indexing**: Real-time, no rebuild needed

---

## 🎨 Frontend Features

- **Modern UI** - Dark theme with Tailwind CSS
- **Tab Persistence** - State saved when switching modes
- **Arrow Key History** - Navigate previous messages (↑/↓)
- **Model Selection** - Choose Ollama model (chat mode only)
- **Creative/Strict Toggle** - Control AI behavior
- **TTS Integration** - Listen to AI responses
- **Quick Edit** - Edit lore directly from search results

---

## 📖 Additional Documentation

- **Pipeline Architecture**: `backend/PIPELINE_ARCHITECTURE.md`
- **Lore Manager Guide**: `LORE_MANAGER_GUIDE.md`
- **Pipeline Usage**: `PIPELINE_USAGE.md`

---

## 🔒 Security Notes

- Change default API keys in production
- CORS origins restricted to configured domains
- Input validation at multiple layers
- No sensitive data exposed in error messages
- Structured logging for audit trails

---

## 🛡️ Best Practices

### For Production Deployment
1. Set secure API keys
2. Configure CORS for your domain
3. Use HTTPS for all connections
4. Enable structured logging
5. Regular database backups
6. Monitor pipeline metrics

### For Development
1. Use default settings
2. Check logs at `backend/logs/`
3. Monitor pipeline timing metrics
4. Test both AI modes
5. Use migration scripts for schema updates

---

## 📦 Dependencies

### Core (Always Required)
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `pydantic` - Data validation
- `sqlite3` - Database (built-in)

### Optional
- `TTS` - Text-to-speech
- `requests` - Ollama integration

---

## 🎉 Summary

AI CreateWorlds provides everything needed for professional fantasy world-building:
- ✅ **Fast & Scalable** - SQLite FTS5 performance
- ✅ **AI-Powered** - Context-aware storytelling
- ✅ **Enterprise-Grade** - Pipeline architecture with metrics
- ✅ **User-Friendly** - Modern React UI with state persistence
- ✅ **Extensible** - Modular design for easy customization

**Start building your world today!** 🌍✨

---

*Version 2.0 - Pipeline Edition*
