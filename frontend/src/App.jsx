import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_BASE = 'http://localhost:8080';

// Tool-specific field definitions
const TOOL_FIELDS = {
  get_lore: [
    { name: 'topic', label: 'Topic', placeholder: 'Crystal Lake', type: 'text' }
  ],
  search_lore: [
    { name: 'query', label: 'Search Query', placeholder: 'Search the archives...', type: 'text' },
    { name: 'top_k', label: 'Max Results', placeholder: '5', type: 'number', defaultValue: 5 }
  ],
  add_event: [
    { name: 'name', label: 'Event Name', placeholder: 'Festival of Cinders', type: 'text' },
    { name: 'description', label: 'Description', placeholder: 'A midsummer festival where embers dance...', type: 'textarea' },
    { name: 'era', label: 'Era', placeholder: 'Age of Prosperity', type: 'text' },
    { name: 'author', label: 'Author (optional)', placeholder: 'anonymous', type: 'text', defaultValue: 'anonymous' },
    { name: 'canonical', label: 'Canonical', type: 'checkbox', defaultValue: false }
  ],
  edit_lore: [
    { name: 'topic', label: 'Topic Name', placeholder: 'Crystal Lake', type: 'text' },
    { name: 'description', label: 'New Description (optional)', placeholder: 'Leave blank to keep current...', type: 'textarea' },
    { name: 'era', label: 'New Era (optional)', placeholder: 'Leave blank to keep current...', type: 'text' }
  ],
  delete_lore: [
    { name: 'topic', label: 'Topic Name to Delete', placeholder: 'User requested information on Dunscaith', type: 'text' }
  ]
};

export default function App() {
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState('');
  const [tools, setTools] = useState([]);
  const [selectedTool, setSelectedTool] = useState('get_lore');
  const [formData, setFormData] = useState({});
  const [result, setResult] = useState('');
  const [audioUrl, setAudioUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [speakers, setSpeakers] = useState([]);
  const [selectedSpeaker, setSelectedSpeaker] = useState('p225');
  
  // Chat mode state
  const [mode, setMode] = useState('tools'); // 'tools' or 'chat'
  const [chatHistory, setChatHistory] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [creativeMode, setCreativeMode] = useState(true); // Toggle for AI creativity
  
  // Message history for arrow key navigation (like terminal)
  const [messageHistory, setMessageHistory] = useState([]);
  const [historyIndex, setHistoryIndex] = useState(-1);
  
  // Store tool state when switching tabs
  const [toolState, setToolState] = useState({
    selectedTool: 'get_lore',
    formData: {},
    result: ''
  });

  // Reset form when tool changes
  useEffect(() => {
    if (mode === 'tools') {
      setFormData({});
      setResult('');
      setAudioUrl(null);
    }
  }, [selectedTool, mode]);

  // Save/restore state when switching modes
  useEffect(() => {
    if (mode === 'tools') {
      // Restore tool state
      setSelectedTool(toolState.selectedTool);
      setFormData(toolState.formData);
      setResult(toolState.result);
    } else {
      // Save current tool state before switching
      setToolState({
        selectedTool,
        formData,
        result
      });
    }
    setAudioUrl(null);
  }, [mode]);

  useEffect(() => {
    // Load models, tools, and TTS speakers on mount
    axios.get(`${API_BASE}/models`)
      .then(res => {
        if (res.data.models && res.data.models.models) {
          setModels(res.data.models.models.map(m => m.name || m));
        }
      })
      .catch(err => console.error('Failed to load models:', err));
    
    axios.get(`${API_BASE}/tools`)
      .then(res => {
        const toolNames = Object.keys(res.data);
        setTools(toolNames);
        if (toolNames.length > 0) setSelectedTool(toolNames[0]);
      })
      .catch(err => console.error('Failed to load tools:', err));
    
    axios.get(`${API_BASE}/tts/speakers`)
      .then(res => {
        if (res.data.speakers && res.data.speakers.length > 0) {
          setSpeakers(res.data.speakers);
          setSelectedSpeaker(res.data.default || res.data.speakers[0]);
        }
      })
      .catch(err => console.error('Failed to load TTS speakers:', err));
  }, []);

  // Auto-regenerate TTS when speaker changes (if audio was already generated)
  useEffect(() => {
    if (audioUrl && result) {
      handleTTS();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedSpeaker]);

  const handleFieldChange = (fieldName, value) => {
    setFormData(prev => ({
      ...prev,
      [fieldName]: value
    }));
  };

  const handleEditLore = (loreEntry) => {
    // Switch to edit_lore tool and populate form
    setSelectedTool('edit_lore');
    setFormData({
      topic: loreEntry.topic,
      description: loreEntry.entry.description || loreEntry.entry.summary || '',
      era: loreEntry.entry.era || ''
    });
    setResult(''); // Clear results to show form
  };

  const handleChat = async () => {
    if (!chatInput.trim()) return;
    
    const userMessage = chatInput;
    setChatInput('');
    setLoading(true);
    
    // Save to message history for arrow key navigation
    setMessageHistory(prev => [...prev, userMessage]);
    setHistoryIndex(-1); // Reset history index
    
    // Add user message to history
    const newHistory = [...chatHistory, { role: 'user', content: userMessage }];
    setChatHistory(newHistory);
    
    try {
      const res = await axios.post(`${API_BASE}/chat`, {
        message: userMessage,
        history: chatHistory,
        model: selectedModel || 'llama3.2:latest',
        creative_mode: creativeMode
      });
      
      // Add AI response to history
      setChatHistory([
        ...newHistory,
        { role: 'assistant', content: res.data.response }
      ]);
    } catch (err) {
      setChatHistory([
        ...newHistory,
        { role: 'assistant', content: `Error: ${err.response?.data?.detail || err.message}` }
      ]);
    }
    
    setLoading(false);
  }

  async function handleRun() {
    if (!selectedTool) return;
    setLoading(true);
    setAudioUrl(null);
    
    try {
      // Build args from form data
      let args = { ...formData };
      
      // Convert top_k to number if present
      if (args.top_k) {
        args.top_k = parseInt(args.top_k) || 5;
      }
      
      // Convert canonical to boolean if present
      if (args.canonical !== undefined) {
        args.canonical = Boolean(args.canonical);
      }
      
      const res = await axios.post(
        `${API_BASE}/call/${selectedTool}`,
        { args }
      );
      setResult(JSON.stringify(res.data, null, 2));
    } catch (err) {
      setResult(`Error: ${err.response?.data?.detail || err.message}`);
    }
    setLoading(false);
  }

  async function handleTTS() {
    if (!result) return;
    // Clear previous audio URL to force new generation
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
      setAudioUrl(null);
    }
    
    try {
      const res = await axios.post(
        `${API_BASE}/tts`,
        { 
          text: result.substring(0, 2000), // Limit text length for TTS
          speaker: selectedSpeaker
        },
        {
          responseType: 'blob'
        }
      );
      const url = URL.createObjectURL(res.data);
      setAudioUrl(url);
    } catch (err) {
      console.error('TTS Error:', err);
      alert('TTS not available. Install TTS dependencies.');
    }
  }

  return (
    <div className="min-h-screen bg-gray-950 text-gray-200 flex flex-col items-center p-8">
      <h1 className="text-3xl font-bold mb-6 text-indigo-400">Fantasy Lore MCP UI</h1>

      <div className="w-full max-w-2xl bg-gray-900 p-6 rounded-2xl shadow-lg space-y-4">
        {/* Mode Toggle */}
        <div className="flex gap-2 mb-4">
          <button
            onClick={() => setMode('tools')}
            className={`flex-1 py-2 px-4 rounded font-semibold transition-colors ${
              mode === 'tools'
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
            }`}
          >
            🛠️ Tools
          </button>
          <button
            onClick={() => setMode('chat')}
            className={`flex-1 py-2 px-4 rounded font-semibold transition-colors ${
              mode === 'chat'
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
            }`}
          >
            💬 Chat with Loremaster
          </button>
        </div>

        {mode === 'tools' ? (
          <>
            {/* Tool Selection */}
            <select 
              className="w-full p-2 rounded bg-gray-800 border border-gray-700 focus:outline-none focus:border-indigo-500" 
              value={selectedTool} 
              onChange={e => setSelectedTool(e.target.value)}
            >
              {tools.map(t => <option key={t} value={t}>{t}</option>)}
            </select>

        {/* Dynamic form fields based on selected tool */}
        <div className="space-y-3">
          {TOOL_FIELDS[selectedTool]?.map(field => (
            <div key={field.name}>
              {field.type === 'checkbox' ? (
                <label className="flex items-center space-x-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData[field.name] || field.defaultValue || false}
                    onChange={e => handleFieldChange(field.name, e.target.checked)}
                    className="w-4 h-4 bg-gray-800 border border-gray-700 rounded focus:ring-indigo-500"
                  />
                  <span className="text-sm font-medium text-gray-300">{field.label}</span>
                </label>
              ) : (
                <>
                  <label className="block text-sm font-medium text-gray-300 mb-1">
                    {field.label}
                  </label>
                  {field.type === 'textarea' ? (
                    <textarea
                      rows="4"
                      placeholder={field.placeholder}
                      value={formData[field.name] || ''}
                      onChange={e => handleFieldChange(field.name, e.target.value)}
                      className="w-full bg-gray-800 p-3 rounded border border-gray-700 focus:outline-none focus:border-indigo-500 text-gray-200"
                    />
                  ) : (
                    <input
                      type={field.type}
                      placeholder={field.placeholder}
                      value={formData[field.name] || field.defaultValue || ''}
                      onChange={e => handleFieldChange(field.name, e.target.value)}
                      className="w-full bg-gray-800 p-3 rounded border border-gray-700 focus:outline-none focus:border-indigo-500 text-gray-200"
                    />
                  )}
                </>
              )}
            </div>
          )) || (
            <p className="text-gray-500 text-center py-4">Select a tool to begin</p>
          )}
        </div>

        <button 
          onClick={handleRun} 
          disabled={loading}
          className="w-full py-2 rounded bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 font-semibold transition-colors"
        >
          {loading ? 'Working...' : 'Run Tool'}
        </button>

        {result && (
          <div className="mt-4">
            <h2 className="text-lg font-semibold text-indigo-400 mb-2">Result</h2>
            <pre className="bg-gray-800 p-3 rounded border border-gray-700 max-h-60 overflow-y-auto whitespace-pre-wrap text-sm">{result}</pre>
            
            {/* Show Edit buttons for search results */}
            {selectedTool === 'search_lore' && (() => {
              try {
                const parsed = JSON.parse(result);
                if (parsed.results && Array.isArray(parsed.results)) {
                  return (
                    <div className="mt-3 space-y-2">
                      <p className="text-sm text-gray-400">Quick Actions:</p>
                      {parsed.results.map((item, idx) => (
                        <button
                          key={idx}
                          onClick={() => handleEditLore(item)}
                          className="block w-full text-left px-3 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm transition-colors"
                        >
                          ✏️ Edit: {item.topic}
                        </button>
                      ))}
                    </div>
                  );
                }
              } catch (e) {
                return null;
              }
            })()}
            
            <div className="space-y-3 mt-3">
              <div className="flex gap-3">
                <button 
                  onClick={() => navigator.clipboard.writeText(result)} 
                  className="px-4 py-2 bg-gray-700 rounded hover:bg-gray-600 transition-colors"
                >
                  📋 Copy
                </button>
                <button 
                  onClick={handleTTS} 
                  className="px-4 py-2 bg-gray-700 rounded hover:bg-gray-600 transition-colors"
                >
                  🔊 Speak
                </button>
                {speakers.length > 0 && (
                  <select 
                    className="px-3 py-2 bg-gray-700 rounded hover:bg-gray-600 transition-colors border border-gray-600 focus:outline-none focus:border-indigo-500"
                    value={selectedSpeaker}
                    onChange={e => setSelectedSpeaker(e.target.value)}
                  >
                    {speakers.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                )}
              </div>
            </div>
            {audioUrl && (
              <audio controls src={audioUrl} className="mt-3 w-full" />
            )}
          </div>
        )}
          </>
        ) : (
          <>
            {/* Chat Mode */}
            
            {/* Model Selection (Chat mode only) */}
            <select 
              className="w-full p-2 rounded bg-gray-800 border border-gray-700 focus:outline-none focus:border-indigo-500 mb-3" 
              value={selectedModel} 
              onChange={e => setSelectedModel(e.target.value)}
            >
              <option value="">Select Ollama Model</option>
              {models.map(m => <option key={m} value={m}>{m}</option>)}
            </select>
            
            {/* Creative Mode Toggle */}
            <div className="flex items-center justify-between p-3 bg-gray-800 rounded-lg mb-3">
              <div className="flex items-center gap-3">
                <span className="text-sm font-medium text-gray-300">Mode:</span>
                <button
                  onClick={() => setCreativeMode(true)}
                  className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
                    creativeMode
                      ? 'bg-purple-600 text-white'
                      : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
                  }`}
                >
                  🎨 Creative
                </button>
                <button
                  onClick={() => setCreativeMode(false)}
                  className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
                    !creativeMode
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
                  }`}
                >
                  📚 Strict
                </button>
              </div>
              <span className="text-xs text-gray-500">
                {creativeMode ? 'Worldbuilding mode' : 'Facts only mode'}
              </span>
            </div>

            <div className="bg-gray-800 rounded-lg p-4 h-96 overflow-y-auto space-y-3 mb-4">
              {chatHistory.length === 0 ? (
                <div className="text-center text-gray-500 mt-20">
                  <p className="text-xl mb-2">🧙 Greetings, traveler!</p>
                  <p>Ask me about the lore, or tell me your tales...</p>
                </div>
              ) : (
                chatHistory.map((msg, idx) => (
                  <div
                    key={idx}
                    className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-[80%] p-3 rounded-lg ${
                        msg.role === 'user'
                          ? 'bg-indigo-600 text-white'
                          : 'bg-gray-700 text-gray-200'
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                    </div>
                  </div>
                ))
              )}
              {loading && (
                <div className="flex justify-start">
                  <div className="bg-gray-700 p-3 rounded-lg">
                    <p className="text-gray-400">Loremaster is consulting the archives...</p>
                  </div>
                </div>
              )}
            </div>

            {/* Chat Input */}
            <div className="flex gap-2">
              <input
                type="text"
                placeholder="Ask about the world, or share your story..."
                value={chatInput}
                onChange={e => setChatInput(e.target.value)}
                onKeyPress={e => e.key === 'Enter' && !loading && handleChat()}
                onKeyDown={(e) => {
                  // Arrow key navigation for message history
                  if (e.key === 'ArrowUp') {
                    e.preventDefault();
                    if (messageHistory.length === 0) return;
                    const newIndex = historyIndex === -1 ? messageHistory.length - 1 : Math.max(0, historyIndex - 1);
                    setHistoryIndex(newIndex);
                    setChatInput(messageHistory[newIndex]);
                  } else if (e.key === 'ArrowDown') {
                    e.preventDefault();
                    if (historyIndex === -1) return;
                    if (historyIndex === messageHistory.length - 1) {
                      setHistoryIndex(-1);
                      setChatInput('');
                    } else {
                      const newIndex = historyIndex + 1;
                      setHistoryIndex(newIndex);
                      setChatInput(messageHistory[newIndex]);
                    }
                  }
                }}
                disabled={loading}
                className="flex-1 bg-gray-800 p-3 rounded border border-gray-700 focus:outline-none focus:border-indigo-500 text-gray-200 disabled:opacity-50"
              />
              <button
                onClick={handleChat}
                disabled={loading || !chatInput.trim()}
                className="px-6 py-3 rounded bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 font-semibold transition-colors"
              >
                Send
              </button>
            </div>

            {/* Chat Controls */}
            {chatHistory.length > 0 && (
              <div className="flex gap-2 mt-3">
                <button
                  onClick={() => {
                    setChatHistory([]);
                    setMessageHistory([]);
                    setHistoryIndex(-1);
                  }}
                  className="flex-1 py-2 text-sm text-gray-400 hover:text-gray-200 transition-colors"
                >
                  Clear History
                </button>
                <button
                  onClick={async () => {
                    const lastAIMessage = [...chatHistory].reverse().find(m => m.role === 'assistant');
                    if (!lastAIMessage) return;
                    
                    if (audioUrl) {
                      URL.revokeObjectURL(audioUrl);
                      setAudioUrl(null);
                    }
                    
                    try {
                      const res = await axios.post(
                        `${API_BASE}/tts`,
                        { text: lastAIMessage.content.substring(0, 2000), speaker: selectedSpeaker },
                        { responseType: 'blob' }
                      );
                      const url = URL.createObjectURL(res.data);
                      setAudioUrl(url);
                    } catch (err) {
                      console.error('TTS Error:', err);
                    }
                  }}
                  disabled={!chatHistory.some(m => m.role === 'assistant')}
                  className="flex-1 py-2 text-sm bg-gray-700 hover:bg-gray-600 disabled:opacity-50 transition-colors rounded"
                >
                  🔊 Speak Last Response
                </button>
                {speakers.length > 0 && (
                  <select 
                    className="px-3 py-2 text-sm bg-gray-700 rounded hover:bg-gray-600 transition-colors border border-gray-600 focus:outline-none focus:border-indigo-500"
                    value={selectedSpeaker}
                    onChange={e => setSelectedSpeaker(e.target.value)}
                  >
                    {speakers.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                )}
              </div>
            )}
            
            {/* Audio Player */}
            {audioUrl && (
              <audio controls src={audioUrl} className="mt-3 w-full" autoPlay />
            )}
          </>
        )}
      </div>

      <footer className="mt-8 text-sm text-gray-500">
        MCP Fantasy Lore Server UI • Powered by Ollama & Coqui TTS
      </footer>
    </div>
  );
}
