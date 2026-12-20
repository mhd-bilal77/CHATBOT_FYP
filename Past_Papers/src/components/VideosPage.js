// src/components/VideoLinksModule.jsx
import React, { useState } from "react";
import "./videos.css"; // Step 5: separate CSS file

const DUMMY_VIDEOS_BY_TOPIC = {
  physics: [
    {
      id: 1,
      title: "Newton's Laws of Motion (Full Explanation)",
      url: "https://www.youtube.com/watch?v=dummy-physics-1",
      level: "Beginner",
      duration: "12:34",
    },
    {
      id: 2,
      title: "Work, Energy and Power Crash Course",
      url: "https://www.youtube.com/watch?v=dummy-physics-2",
      level: "Intermediate",
      duration: "18:05",
    },
  ],
  chemistry: [
    {
      id: 3,
      title: "Introduction to Atomic Structure",
      url: "https://www.youtube.com/watch?v=dummy-chem-1",
      level: "Beginner",
      duration: "10:20",
    },
    {
      id: 4,
      title: "Chemical Bonding in 20 Minutes",
      url: "https://www.youtube.com/watch?v=dummy-chem-2",
      level: "Intermediate",
      duration: "20:10",
    },
  ],
  maths: [
    {
      id: 5,
      title: "Quadratic Equations Made Easy",
      url: "https://www.youtube.com/watch?v=dummy-maths-1",
      level: "Beginner",
      duration: "14:50",
    },
    {
      id: 6,
      title: "Trigonometry Crash Course",
      url: "https://www.youtube.com/watch?v=dummy-maths-2",
      level: "Intermediate",
      duration: "22:07",
    },
  ],
};

const VideosPage = () => {
  const [query, setQuery] = useState("");
  const [videos, setVideos] = useState([]);
  const [submittedTopic, setSubmittedTopic] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();

    const normalized = query.trim().toLowerCase();
    setSubmittedTopic(query.trim());

    if (!normalized) {
      setVideos([]);
      return;
    }

    // Simple dummy search: match pre-defined topics,
    // otherwise return a generic fallback list
    const matchedVideos = DUMMY_VIDEOS_BY_TOPIC[normalized] || [
      {
        id: 101,
        title: `Introduction to ${query}`,
        url: "https://www.youtube.com/watch?v=dummy-generic-1",
        level: "Beginner",
        duration: "09:45",
      },
      {
        id: 102,
        title: `${query} – Important Concepts Explained`,
        url: "https://www.youtube.com/watch?v=dummy-generic-2",
        level: "Intermediate",
        duration: "16:30",
      },
    ];

    setVideos(matchedVideos);
  };

  return (
    <div className="video-page-wrapper">
    <div className="video-links-module">
      {/* Header / Intro */}
      <header className="video-links-header">
        <div className="video-links-title-group">
          <div className="video-icon-pulse">
            <span>🎬</span>
          </div>
          <div>
            <h1 className="video-links-title">Video Learning Hub</h1>
            <p className="video-links-subtitle">
              Search any topic and explore hand-picked video resources.
            </p>
          </div>
        </div>
      </header>

      {/* Search Box (Step 1) */}
      <form className="video-search-form" onSubmit={handleSubmit}>
        <input
          type="text"
          className="video-search-input"
          placeholder="e.g. Newton's laws, Quadratic Equations, Chemical Bonding..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button type="submit" className="video-search-button">
          🔍 Search
        </button>
      </form>

      <section className="video-results-section">
  {submittedTopic && (
    <h2 className="video-results-heading animated-underline">
      Results for: <span>{submittedTopic}</span>
    </h2>
  )}

  {!submittedTopic && (
    <>
      {/* NEW: Welcome block when no topic is submitted */}
      <div className="video-welcome-block">
        <div className="video-welcome-text">
          <h2>Welcome to the Video Section</h2>
          <p>
            Find high‑quality explanations, crash courses, and concept
            overviews for your subjects. Type any topic above to get
            curated video links — perfect for quick revision or deep study.
          </p>
        </div>

        <div className="video-welcome-illustration">
          <div className="video-welcome-circle video-welcome-circle-1" />
          <div className="video-welcome-circle video-welcome-circle-2" />
          <div className="video-welcome-screen">
            <span className="video-welcome-play">▶</span>
            <span className="video-welcome-wave video-welcome-wave-1" />
            <span className="video-welcome-wave video-welcome-wave-2" />
          </div>
        </div>
      </div>

      <p className="video-placeholder-text">
        Type a topic in the search box above to see related video links.
      </p>
    </>
  )}

  {submittedTopic && videos.length === 0 && (
    <p className="video-placeholder-text">
      No videos found for this topic. Try another keyword.
    </p>
  )}

  {/* Cards grid */}
  <div className="video-cards-grid">
    {videos.map((video, index) => (
      <a
        href={video.url}
        key={video.id}
        target="_blank"
        rel="noopener noreferrer"
        className="video-card"
        style={{ animationDelay: `${index * 80}ms` }}
      >
        <div className="video-card-icon-wrapper">
          <div className="video-card-icon">▶</div>
        </div>
        <div className="video-card-content">
          <h3 className="video-card-title">{video.title}</h3>
          <p className="video-card-meta">
            <span className="video-badge">{video.level}</span>
            <span className="video-duration">{video.duration}</span>
          </p>
          <p className="video-card-hover-text">
            Click to open video in a new tab
          </p>
        </div>
        <span className="video-card-glow" />
      </a>
    ))}
  </div>
</section>
      </div>
    </div>
  );
};

export default VideosPage;
