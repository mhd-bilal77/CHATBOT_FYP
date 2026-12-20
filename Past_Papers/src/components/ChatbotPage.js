// src/components/ChatbotPage.jsx
import React, { useState, useEffect, useRef } from 'react';
import './chatbot.css';
import MessageBubble from './MessageBubble';
import AnimatedBot from './AnimatedBot';
import { chatbot as chatbotApi, notes as notesApi, readableDraft } from '../services/api';

const TABS = { GENERAL: 'GENERAL', RAG: 'RAG' };

const ChatbotPage = () => {
  const [activeTab, setActiveTab] = useState(TABS.GENERAL);

  // One message list per tab
  const [messages, setMessages] = useState({
    [TABS.GENERAL]: [
      {
        id: 1,
        sender: 'bot',
        text: "Hi! I'm your study assistant. How can I help you today?",
      },
    ],
    [TABS.RAG]: [
      {
        id: 2,
        sender: 'bot',
        text: 'Select one or more notes from the panel, then ask me anything about them.',
      },
    ],
  });

  const [inputValue, setInputValue] = useState('');
  const [isBotTyping, setIsBotTyping] = useState(false);
  // The answer so far, shown while the AI is still writing it
  const [draft, setDraft] = useState('');

  // RAG: list of available notes & selected ones
  const [availableNotes, setAvailableNotes] = useState([]);
  const [selectedNoteIds, setSelectedNoteIds] = useState([]);
  const [notesLoading, setNotesLoading] = useState(false);

  const messagesEndRef = useRef(null);

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, activeTab, isBotTyping, draft]);

  // Load notes when RAG tab opens
  useEffect(() => {
    if (activeTab === TABS.RAG && availableNotes.length === 0) {
      fetchNotes();
    }
  }, [activeTab]);

  const fetchNotes = async () => {
    setNotesLoading(true);
    try {
      const data = await notesApi.list();
      setAvailableNotes(data);
    } catch (e) {
      console.error('Failed to load notes:', e);
    } finally {
      setNotesLoading(false);
    }
  };

  const toggleNoteSelection = (id) => {
    setSelectedNoteIds((prev) =>
      prev.includes(id) ? prev.filter((n) => n !== id) : [...prev, id]
    );
  };

  const addMessage = (tab, msg) => {
    setMessages((prev) => ({
      ...prev,
      [tab]: [...prev[tab], msg],
    }));
  };

  const handleSend = async () => {
    const trimmed = inputValue.trim();
    if (!trimmed || isBotTyping) return;

    if (activeTab === TABS.RAG && selectedNoteIds.length === 0) {
      addMessage(TABS.RAG, {
        id: Date.now(),
        sender: 'bot',
        text: '⚠️ Please select at least one note from the panel before asking a question in RAG mode.',
      });
      return;
    }

    const userMsg = { id: Date.now(), sender: 'user', text: trimmed };
    addMessage(activeTab, userMsg);
    setInputValue('');
    setIsBotTyping(true);

    try {
      const payload = {
        message: trimmed,
        mode: activeTab,
        selected_note_ids: activeTab === TABS.RAG ? selectedNoteIds : [],
      };

      const data = await chatbotApi.stream(payload, (soFar) => setDraft(readableDraft(soFar)));

      let cleanText = data.response
        .replace(/â€™/g, "'")
        .replace(/â€"/g, '—')
        .replace(/â€œ/g, '"')
        .replace(/â€/g, '"')
        .replace(/Â/g, '')
        .replace(/â€¢/g, '•');

      addMessage(activeTab, { id: Date.now() + 1, sender: 'bot', text: cleanText });
    } catch (e) {
      addMessage(activeTab, {
        id: Date.now() + 1,
        sender: 'bot',
        text: `Sorry, I encountered an error: ${e.message || 'Please try again.'}`,
      });
    } finally {
      setIsBotTyping(false);
      setDraft('');
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const currentMessages = messages[activeTab];

  return (
    <div className="chatbot-page">
      <div className="chatbot-container">
        {/* Main chat panel */}
        <div className="chat-panel">
          <header className="chat-header">
            <div className="chat-header-left">
              <AnimatedBot />
              <div>
                <h1 className="chat-title">Chatbot Assistant</h1>
                <p className="chat-subtitle">Ask questions or use RAG mode with your notes.</p>
              </div>
            </div>

            <div className="chat-tabs">
              <button
                className={`chat-tab ${activeTab === TABS.GENERAL ? 'active' : ''}`}
                onClick={() => setActiveTab(TABS.GENERAL)}
              >
                General Q&amp;A
              </button>
              <button
                className={`chat-tab ${activeTab === TABS.RAG ? 'active' : ''}`}
                onClick={() => setActiveTab(TABS.RAG)}
              >
                RAG Mode
              </button>
            </div>
          </header>

          <div className="chat-messages">
            {currentMessages.map((msg) => (
              <MessageBubble key={msg.id} sender={msg.sender} text={msg.text} />
            ))}
            {isBotTyping && (draft
              ? <MessageBubble sender="bot" text={draft} />
              : <MessageBubble sender="bot" isTyping text="Typing…" />)}
            <div ref={messagesEndRef} />
          </div>

          <div className="chat-input-area">
            <textarea
              className="chat-input"
              placeholder={
                activeTab === TABS.GENERAL
                  ? 'Ask any question about your syllabus…'
                  : 'Ask a question based on your selected notes…'
              }
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              rows={1}
            />
            <button className="chat-send-btn" onClick={handleSend} disabled={isBotTyping}>
              {isBotTyping ? 'Wait…' : 'Send'}
            </button>
          </div>
        </div>

        {/* Side panel */}
        <aside className="side-panel">
          {activeTab === TABS.GENERAL && (
            <div className="side-section info">
              <h2>Tips</h2>
              <ul>
                <li>Ask one clear question at a time.</li>
                <li>Mention your class and subject for better answers.</li>
                <li>Switch to RAG Mode to query your uploaded notes directly.</li>
              </ul>
            </div>
          )}

          {activeTab === TABS.RAG && (
            <div className="side-section">
              <h2>Select Notes</h2>
              <p className="side-description">
                Choose which notes the chatbot should use to answer your question.
              </p>

              {notesLoading && <p className="side-loading">Loading notes…</p>}

              {!notesLoading && availableNotes.length === 0 && (
                <p className="side-empty">
                  No notes available yet. Ask your admin to upload some.
                </p>
              )}

              <div className="side-list">
                {availableNotes.map((note) => {
                  const selected = selectedNoteIds.includes(note.id);
                  return (
                    <button
                      key={note.id}
                      className={`side-pill ${selected ? 'selected' : ''}`}
                      onClick={() => toggleNoteSelection(note.id)}
                      title={`${note.class_name} · ${note.subject}`}
                    >
                      <span className="side-pill-title">{note.title}</span>
                      <span className="side-pill-meta">{note.class_name} · {note.subject}</span>
                    </button>
                  );
                })}
              </div>

              {selectedNoteIds.length > 0 && (
                <p className="side-selected-count">
                  {selectedNoteIds.length} note{selectedNoteIds.length > 1 ? 's' : ''} selected
                </p>
              )}

              <button
                className="side-refresh-btn"
                onClick={fetchNotes}
                disabled={notesLoading}
              >
                🔄 Refresh Notes
              </button>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
};

export default ChatbotPage;