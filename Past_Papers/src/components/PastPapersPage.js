// src/components/PastPapersPage.jsx
import React, { useState, useEffect } from 'react';
import './pastpapers.css';
import { pastPapers as papersApi, paperGen, readableDraft } from '../services/api';

const SUBJECTS = [
  'Chemistry', 'Biology', 'Computer', 'Maths', 'English',
  'Urdu', 'Islamiat', 'Pakistan Studies', 'Physics',
];

const DIFFICULTY_OPTIONS = [
  { value: 'easy', label: '🟢 Easy' },
  { value: 'medium', label: '🟡 Medium' },
  { value: 'hard', label: '🔴 Hard' },
];

const PastPapersPage = () => {
  const [allPapers, setAllPapers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedSubject, setSelectedSubject] = useState(null);
  const [selectedPaper, setSelectedPaper] = useState(null);

  // Paper generation state
  const [difficulty, setDifficulty] = useState('medium');
  // 5 takes about 1–2 minutes on a laptop CPU; above ~8 the answer guide can be cut short
  const [numQuestions, setNumQuestions] = useState(5);
  // The paper so far, shown while the AI is still writing it
  const [paperDraft, setPaperDraft] = useState('');
  const [generating, setGenerating] = useState(false);
  const [generatedPaper, setGeneratedPaper] = useState(null);
  const [genError, setGenError] = useState(null);

  // Load papers from API
  useEffect(() => {
    fetchPapers();
  }, []);

  const fetchPapers = async (params = {}) => {
    setLoading(true);
    try {
      const data = await papersApi.list(params);
      setAllPapers(data);
    } catch (e) {
      console.error('Failed to fetch papers:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleSubjectClick = (subject) => {
    setSelectedSubject(subject);
    setSelectedPaper(null);
    setGeneratedPaper(null);
    setGenError(null);
  };

  const handlePaperSelect = (paper) => {
    setSelectedPaper(paper);
    setGeneratedPaper(null);
    setGenError(null);
  };

  const handleGenerate = async () => {
    if (!selectedPaper) return;
    setGenerating(true);
    setGeneratedPaper(null);
    setGenError(null);
    setPaperDraft('');

    try {
      const result = await paperGen.stream({
        past_paper_id: selectedPaper.id,
        difficulty,
        num_questions: numQuestions,
      }, (soFar) => setPaperDraft(readableDraft(soFar)));
      setGeneratedPaper(result);
    } catch (e) {
      setGenError(e.message || 'Paper generation failed. Please try again.');
    } finally {
      setGenerating(false);
      setPaperDraft('');
    }
  };

  // Papers for the selected subject
  const subjectPapers = selectedSubject
    ? allPapers.filter((p) => p.subject === selectedSubject)
    : [];

  return (
    <div className="pastpapers-page">
      <div className="pastpapers-container">
        {/* Header */}
        <header className="pastpapers-header">
          <div>
            <h1>Past Papers</h1>
            <p>Browse subject-wise past papers, view PDFs, and generate AI-powered practice papers.</p>
          </div>
          <div className="pastpapers-header-icon">
            <span className="book-icon">📄</span>
          </div>
        </header>

        {loading && <p className="pp-loading">Loading papers…</p>}

        <div className="pastpapers-layout">
          {/* ── Subject list ────────────────────────────────────────────────── */}
          <section className="subjects-section">
            <h2 className="section-title">Subjects</h2>
            <div className="subjects-grid">
              {SUBJECTS.map((subject) => {
                const count = allPapers.filter((p) => p.subject === subject).length;
                return (
                  <button
                    key={subject}
                    className={`subject-card ${selectedSubject === subject ? 'active' : ''}`}
                    onClick={() => handleSubjectClick(subject)}
                  >
                    <div className="subject-icon">📘</div>
                    <span className="subject-name">{subject}</span>
                    {count > 0 && <span className="subject-count">{count}</span>}
                  </button>
                );
              })}
            </div>
          </section>

          {/* ── Papers list ──────────────────────────────────────────────────── */}
          <section className="papers-section">
            <h2 className="section-title">
              {selectedSubject ? `${selectedSubject} · Papers` : 'Papers'}
            </h2>

            {!selectedSubject && (
              <p className="placeholder-text">Select a subject to view its past papers.</p>
            )}

            {selectedSubject && subjectPapers.length === 0 && !loading && (
              <p className="placeholder-text">
                No papers uploaded for {selectedSubject} yet.
              </p>
            )}

            {selectedSubject && (
              <div className="papers-list">
                {subjectPapers.map((paper, i) => (
                  <div
                    key={paper.id}
                    className={`paper-card ${selectedPaper?.id === paper.id ? 'selected' : ''}`}
                    style={{ animationDelay: `${i * 60}ms` }}
                    onClick={() => handlePaperSelect(paper)}
                  >
                    <div className="paper-info">
                      <div className="paper-year">
                        <span className="paper-year-text">{paper.year}</span>
                        <span className="paper-exam-type">{paper.exam_type}</span>
                      </div>
                      <p className="paper-subject">{paper.subject} · {paper.class_name}</p>
                      <p className="paper-title">{paper.title}</p>
                    </div>
                    <div className="paper-actions">
                      {paper.file && (
                        <a
                          href={paper.file}
                          download
                          className="btn-outline"
                          onClick={(e) => e.stopPropagation()}
                        >
                          ⬇ Download
                        </a>
                      )}
                      <button
                        className="btn-primary"
                        onClick={(e) => { e.stopPropagation(); handlePaperSelect(paper); }}
                      >
                        👁 View
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* ── Preview + Generate ────────────────────────────────────────────── */}
          <section className="preview-section">
            <h2 className="section-title">Paper Preview &amp; Generate</h2>

            {!selectedPaper && (
              <div className="preview-placeholder">
                <p>Select a paper to preview and generate practice questions.</p>
              </div>
            )}

            {selectedPaper && (
              <>
                {/* PDF Viewer */}
                <div className="preview-card">
                  <div className="preview-header">
                    <div>
                      <h3>{selectedPaper.subject} – {selectedPaper.year} {selectedPaper.exam_type}</h3>
                      <p className="preview-meta">{selectedPaper.class_name} · {selectedPaper.title}</p>
                    </div>
                    <span className="preview-icon">📑</span>
                  </div>

                  {selectedPaper.file ? (
                    <div className="pdf-viewer-wrapper">
                      <iframe
                        src={selectedPaper.file}
                        title="Past Paper PDF"
                        className="pdf-iframe"
                      />
                      <p className="pdf-fallback">
                        Can't see the PDF?{' '}
                        <a href={selectedPaper.file} target="_blank" rel="noreferrer">
                          Open in a new tab
                        </a>
                      </p>
                    </div>
                  ) : (
                    <p className="preview-no-file">No PDF file available for this paper.</p>
                  )}
                </div>

                {/* Generate Paper */}
                <div className="generate-card">
                  <h3 className="generate-title">🤖 Generate Practice Paper</h3>
                  <p className="generate-desc">
                    AI will analyse the topics in this past paper and generate NEW questions
                    (not copied) at your chosen difficulty.
                  </p>

                  <div className="generate-controls">
                    <div className="control-group">
                      <label>Difficulty</label>
                      <div className="difficulty-options">
                        {DIFFICULTY_OPTIONS.map((opt) => (
                          <button
                            key={opt.value}
                            className={`difficulty-btn ${difficulty === opt.value ? 'active' : ''}`}
                            onClick={() => setDifficulty(opt.value)}
                          >
                            {opt.label}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="control-group">
                      <label>Number of Questions: <strong>{numQuestions}</strong></label>
                      <input
                        type="range"
                        min={1}
                        max={10}
                        value={numQuestions}
                        onChange={(e) => setNumQuestions(Number(e.target.value))}
                        className="questions-slider"
                      />
                      <p className="generate-desc">
                        5 questions take about 1–2 minutes. Up to 8 get a complete answer guide.
                      </p>
                    </div>

                    <button
                      className="generate-btn"
                      onClick={handleGenerate}
                      disabled={generating}
                    >
                      {generating ? (
                        <span className="generating-spinner">Generating…</span>
                      ) : (
                        '⚡ Generate Paper'
                      )}
                    </button>
                  </div>

                  {genError && (
                    <div className="gen-error">
                      <p>❌ {genError}</p>
                    </div>
                  )}

                  {generating && (
                    <div className="gen-result">
                      <div className="gen-result-header">
                        <h4>
                          {paperDraft
                            ? 'Writing your paper… (keep this page open)'
                            : 'Reading the past paper… the first questions appear in under a minute'}
                        </h4>
                      </div>
                      {paperDraft && <pre className="gen-result-text">{paperDraft}</pre>}
                    </div>
                  )}

                  {generatedPaper && (
                    <div className="gen-result">
                      <div className="gen-result-header">
                        <h4>
                          Generated {generatedPaper.paper_info.difficulty.charAt(0).toUpperCase()
                            + generatedPaper.paper_info.difficulty.slice(1)} Paper
                          – {generatedPaper.paper_info.subject} ({generatedPaper.paper_info.class_name})
                        </h4>
                        <button
                          className="copy-btn"
                          onClick={() => navigator.clipboard.writeText(generatedPaper.generated_paper)}
                        >
                          📋 Copy
                        </button>
                      </div>
                      <pre className="gen-result-text">{generatedPaper.generated_paper}</pre>
                    </div>
                  )}
                </div>
              </>
            )}
          </section>
        </div>
      </div>
    </div>
  );
};

export default PastPapersPage;