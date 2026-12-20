// src/App.js
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import './App.css';

import LoginForm from './components/LoginForm';
import SignupForm from './components/SignupForm';
import StudentDashboard from './components/StudentDashboard';
import AdminDashboard from './components/AdminDashboard';
import ChatbotPage from './components/ChatbotPage';
import PastPapersPage from './components/PastPapersPage';
import VideosPage from './components/VideosPage';

function App() {
  return (
    <Router>
      <div className="App">
        <Routes>
          <Route path="/" element={<Navigate to="/signup" replace />} />
          <Route path="/signup" element={<SignupForm />} />
          <Route path="/login" element={<LoginForm />} />
          <Route path="/student-dashboard" element={<StudentDashboard />} />
          <Route path="/chatbot" element={<ChatbotPage />} />
          <Route path="/past-papers" element={<PastPapersPage />} />
          <Route path="/videos" element={<VideosPage />} />
          <Route path="/admin-dashboard" element={<AdminDashboard />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;