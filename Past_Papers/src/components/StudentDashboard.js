import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";   // ⬅ added useNavigate
import { auth } from "../services/api";
import "./student.css";

const StudentDashboard = () => {
  const navigate = useNavigate();                       // ⬅ hook for redirect

  // Logged-in user, saved by LoginForm
  const [user, setUser] = useState({
    name: localStorage.getItem("userName") || "Student",
    email: localStorage.getItem("userEmail") || "",
    classLevel: localStorage.getItem("userClass") || "9th",
  });

  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [isResetOpen, setIsResetOpen] = useState(false);
  const [newPassword, setNewPassword] = useState("");

  const toggleProfileMenu = () => {
    setIsProfileOpen((prev) => !prev);
  };

  const handleClassChange = (e) => {
    const updatedClass = e.target.value;
    setUser((prev) => ({ ...prev, classLevel: updatedClass }));
    // TODO: call API / context update here
  };

  const openResetPassword = () => {
    setIsResetOpen(true);
    setIsProfileOpen(false);
  };

  const closeResetPassword = () => {
    setIsResetOpen(false);
    setNewPassword("");
  };

  const handleResetPassword = (e) => {
    e.preventDefault();
    // TODO: call your reset password API here with `newPassword`
    console.log("New password:", newPassword);
    closeResetPassword();
  };

  // 🔹 LOGOUT HANDLER
  const handleLogout = async () => {
    await auth.logout();   // ends the token and clears the saved login
    navigate("/login");
  };

  return (
    <div className="dashboard-container">
      {/* Animated robot-ish background element (optional visual) */}
      <div className="robot-orbit"></div>

      <div className="dashboard-header">
        <div className="header-left">
          <h1>Student Dashboard</h1>
          <p className="header-subtitle">
            Stay on track with your learning journey.
          </p>
        </div>

        {/* Profile Menu (with Logout) */}
        <div className="profile-wrapper">
          <button className="profile-trigger" onClick={toggleProfileMenu}>
            <div className="avatar-circle">
              {user.name.charAt(0).toUpperCase()}
            </div>
            <div className="profile-info">
              <span className="profile-name">{user.name}</span>
              <span className="profile-class">Class {user.classLevel}</span>
            </div>
            <span className={`chevron ${isProfileOpen ? "open" : ""}`}>▾</span>
          </button>

          {isProfileOpen && (
            <div className="profile-menu">
              <div className="profile-menu-header">
                <p className="profile-menu-name">{user.name}</p>
                <p className="profile-menu-email">{user.email}</p>
              </div>

              <div className="profile-menu-section">
                <label htmlFor="class-select">Class</label>
                <select
                  id="class-select"
                  value={user.classLevel}
                  onChange={handleClassChange}
                >
                  <option value="9th">9th</option>
                  <option value="10th">10th</option>
                </select>
              </div>

              <button className="profile-menu-btn" onClick={openResetPassword}>
                Reset Password
              </button>

              {/* 🔹 New Logout button */}
              <button
                className="profile-menu-btn profile-menu-logout"
                onClick={handleLogout}
              >
                Log Out
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="dashboard-content">
        <div className="welcome-card">
          <div className="welcome-robot">
            <div className="robot-head">
              <div className="robot-eye left"></div>
              <div className="robot-eye right"></div>
              <div className="robot-antenna"></div>
            </div>
          </div>
          <div className="welcome-text">
            <h2>Welcome, {user.name.split(' ')[0]}</h2>

            <p>
              You have successfully logged in to your student dashboard. Explore
              your learning tools below.
            </p>
          </div>
        </div>

        <div className="dashboard-grid">
          {/* Card 1: Chatbot */}
          <Link to="/chatbot" className="dashboard-card">
            <div className="card-icon">🤖</div>
            <h3>Chatbot</h3>
            <p>
              Ask questions, clarify concepts, and get instant help with your
              studies.
            </p>
            <span className="card-link">Open Chatbot →</span>
          </Link>

          {/* Card 2: Past Papers */}
          <Link to="/past-papers" className="dashboard-card">
            <div className="card-icon">📚</div>
            <h3>Past Papers</h3>
            <p>
              Practice from previous years’ exam papers and track your progress.
            </p>
            <span className="card-link">View Past Papers →</span>
          </Link>

          {/* Card 3: Video Links */}
          <Link to="/videos" className="dashboard-card">
            <div className="card-icon">🎥</div>
            <h3>Video Links</h3>
            <p>
              Watch curated video lessons to understand topics quickly and
              clearly.
            </p>
            <span className="card-link">Browse Videos →</span>
          </Link>
        </div>
      </div>

      {/* Reset Password Modal */}
      {isResetOpen && (
        <div className="modal-backdrop" onClick={closeResetPassword}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>Reset Password</h2>
            <p>Enter a new password for your account.</p>
            <form onSubmit={handleResetPassword}>
              <label htmlFor="new-password">New Password</label>
              <input
                id="new-password"
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                minLength={6}
              />
              <div className="modal-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={closeResetPassword}
                >
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Save Password
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default StudentDashboard;