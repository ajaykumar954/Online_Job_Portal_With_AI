import React from 'react';
import { Plus, UploadCloud, Database } from 'lucide-react';

export default function Header({ activeTab, onOpenJobModal, onOpenUploadModal, onSeedDemo, isSeeding }) {
  const titles = {
    dashboard: {
      title: 'Recruiter Dashboard',
      subtitle: 'Real-time overview of active jobs, candidate submissions, and AI match analytics.',
    },
    jobs: {
      title: 'Job Openings',
      subtitle: 'Manage job postings and review NLP-structured requirements.',
    },
    candidates: {
      title: 'Candidate Talent Pool',
      subtitle: 'Review parsed CVs, extracted skills, and experience profiles.',
    },
    matching: {
      title: 'AI Candidate Matching',
      subtitle: 'Run multi-factor semantic and skill matching with explainable scores.',
    },
    shortlist: {
      title: 'Shortlisted Talent',
      subtitle: 'Ranked candidates filtered against thresholds and requirements.',
    },
    interviews: {
      title: 'Interview Invitations',
      subtitle: 'Generate tailored interview invitations and track status.',
    },
  };

  const current = titles[activeTab] || titles.dashboard;

  return (
    <header className="top-header">
      <div className="header-title-wrap">
        <h1>{current.title}</h1>
        <div className="header-subtitle">{current.subtitle}</div>
      </div>

      <div className="header-actions">
        <button
          className="btn btn-secondary btn-sm"
          onClick={onSeedDemo}
          disabled={isSeeding}
          title="Seed sample Python Backend Developer job and Ajay Kumar candidate"
        >
          <Database size={15} />
          <span>{isSeeding ? 'Seeding...' : 'Seed Demo Data'}</span>
        </button>

        <button className="btn btn-secondary btn-sm" onClick={onOpenUploadModal}>
          <UploadCloud size={15} />
          <span>Upload CV</span>
        </button>

        <button className="btn btn-primary btn-sm" onClick={onOpenJobModal}>
          <Plus size={15} />
          <span>Create Job</span>
        </button>
      </div>
    </header>
  );
}
