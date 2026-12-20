// src/components/MessageBubble.jsx
import React from "react";
import "./chatbot.css";

const MessageBubble = ({ sender, text, isTyping = false }) => {
  const isUser = sender === "user";

  return (
    <div className={`message-row ${isUser ? "from-user" : "from-bot"}`}>
      {!isUser && (
        <div className="message-avatar">
          <span>🤖</span>
        </div>
      )}
      <div className={`message-bubble ${isUser ? "user" : "bot"}`}>
        {isTyping ? (
          <div className="typing-indicator">
            <span></span>
            <span></span>
            <span></span>
          </div>
        ) : (
          <p>{text}</p>
        )}
      </div>
    </div>
  );
};

export default MessageBubble;