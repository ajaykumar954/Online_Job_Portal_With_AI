import React, { useState, useEffect, useCallback } from 'react';
import * as api from './api';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import Dashboard from './components/Dashboard';
import JobList from './components/JobList';
import JobForm from './components/JobForm';
import JobDetails from './components/JobDetails';
import CandidateList from './components/CandidateList';
import CandidateDetails from './components/CandidateDetails';
import CVUpload from './components/CVUpload';
import MatchingResults from './components/MatchingResults';
import Shortlist from './components/Shortlist';
import InterviewManager from './components/InterviewManager';
import { CheckCircle2, AlertCircle, Info } from 'lucide-react';

export default function App() {
  // Navigation
  const [activeTab, setActiveTab] = useState('dashboard');

  // Core Data
  const [stats, setStats] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [interviews, setInterviews] = useState([]);

  // Matching & Shortlisting state
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [matchData, setMatchData] = useState(null);
  const [shortlistData, setShortlistData] = useState([]);

  // Loading States
  const [isLoading, setIsLoading] = useState(false);
  const [isMatching, setIsMatching] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isSavingJob, setIsSavingJob] = useState(false);
  const [isSeeding, setIsSeeding] = useState(false);

  // Modals
  const [isJobModalOpen, setIsJobModalOpen] = useState(false);
  const [editingJob, setEditingJob] = useState(null);
  const [inspectingJob, setInspectingJob] = useState(null);

  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [inspectingCandidate, setInspectingCandidate] = useState(null);

  const [interviewModal, setInterviewModal] = useState({
    isOpen: false,
    candidateId: null,
    jobId: null,
  });

  // Toasts
  const [toasts, setToasts] = useState([]);

  const showToast = useCallback((message, type = 'info') => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  // --- Initial Data Loading ---
  const refreshAllData = useCallback(async () => {
    try {
      setIsLoading(true);
      const [dashStats, jobList, candList, intList] = await Promise.allSettled([
        api.getDashboardStats(),
        api.getJobs(),
        api.getCandidates(),
        api.getInterviews(),
      ]);

      if (dashStats.status === 'fulfilled') setStats(dashStats.value);
      if (jobList.status === 'fulfilled') {
        setJobs(jobList.value);
        if (jobList.value.length > 0 && !selectedJobId) {
          setSelectedJobId(jobList.value[0].id);
        }
      }
      if (candList.status === 'fulfilled') setCandidates(candList.value);
      if (intList.status === 'fulfilled') setInterviews(intList.value);
    } catch (err) {
      console.error('Failed to load initial data:', err);
      showToast('Unable to connect to backend service. Please verify port 8000.', 'error');
    } finally {
      setIsLoading(false);
    }
  }, [selectedJobId, showToast]);

  useEffect(() => {
    refreshAllData();
  }, []);

  // --- Job Handlers ---
  const handleSaveJob = async (formData) => {
    try {
      setIsSavingJob(true);
      if (editingJob?.id) {
        await api.updateJob(editingJob.id, formData);
        showToast(`Job "${formData.title}" updated successfully.`, 'success');
      } else {
        const created = await api.createJob(formData);
        showToast(`Job "${created.title}" created and analyzed by NLP.`, 'success');
        setSelectedJobId(created.id);
      }
      setIsJobModalOpen(false);
      setEditingJob(null);
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to save job.', 'error');
    } finally {
      setIsSavingJob(false);
    }
  };

  const handleDeleteJob = async (jobId) => {
    if (!jobId) {
      showToast('Invalid job ID.', 'error');
      return;
    }
    try {
      await api.deleteJob(jobId);
      showToast('Job opening deleted.', 'info');
      if (selectedJobId === jobId) setSelectedJobId(null);
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to delete job.', 'error');
    }
  };

  // --- Candidate & CV Upload Handlers ---
  const handleUploadSingleCV = async (file) => {
    try {
      setIsUploading(true);
      const res = await api.uploadCV(file);
      showToast(`CV for "${res.name || file.name}" parsed successfully.`, 'success');
      refreshAllData();
      return res;
    } catch (err) {
      showToast(err.message || 'CV processing failed.', 'error');
      throw err;
    } finally {
      setIsUploading(false);
    }
  };

  const handleUploadBatchCV = async (files) => {
    try {
      setIsUploading(true);
      const results = await api.batchUploadCV(files);
      showToast(`Batch uploaded and processed ${results.length} resumes.`, 'success');
      refreshAllData();
      return results;
    } catch (err) {
      showToast(err.message || 'Batch upload encountered an error.', 'error');
      throw err;
    } finally {
      setIsUploading(false);
    }
  };

  const handleDeleteCandidate = async (candId) => {
    if (!candId) {
      showToast('Invalid candidate ID.', 'error');
      return;
    }
    try {
      await api.deleteCandidate(candId);
      showToast('Candidate profile removed.', 'info');
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to remove candidate.', 'error');
    }
  };

  // --- Matching Handlers ---
  const handleRunMatching = async (jobId) => {
    if (!jobId) {
      showToast('Invalid job selection.', 'error');
      return;
    }
    try {
      setIsMatching(true);
      setActiveTab('matching');
      setSelectedJobId(jobId);
      const results = await api.matchJob(jobId);
      setMatchData(results);
      showToast(`AI Matching completed: evaluated ${results.total_matches} candidates.`, 'success');
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Unable to run AI matching. Please try again.', 'error');
    } finally {
      setIsMatching(false);
    }
  };

  const handleSelectJobForMatching = async (jobId) => {
    setSelectedJobId(jobId);
    if (!jobId) {
      setMatchData(null);
      return;
    }
    try {
      setIsMatching(true);
      const existing = await api.getMatchResults(jobId);
      setMatchData(existing);
    } catch (err) {
      // If no prior matches, clear view
      setMatchData(null);
    } finally {
      setIsMatching(false);
    }
  };

  // --- Shortlist Handlers ---
  const handleLoadShortlist = async (jobId) => {
    if (!jobId) return;
    try {
      const data = await api.getShortlist(jobId);
      setShortlistData(data);
    } catch (err) {
      setShortlistData([]);
    }
  };

  const handleCreateShortlist = async (jobId, criteria = {}) => {
    if (!jobId) {
      showToast('Invalid job selection.', 'error');
      return;
    }
    try {
      setIsLoading(true);
      const data = await api.createShortlist(jobId, criteria);
      setShortlistData(data);
      setActiveTab('shortlist');
      showToast(`Shortlist generated with ${data.length} candidates ranked.`, 'success');
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to generate shortlist. Run AI matching first.', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  const handleUpdateShortlistStatus = async (shortlistId, newStatus) => {
    if (!shortlistId) return;
    try {
      await api.updateShortlist(shortlistId, { status: newStatus });
      showToast(`Candidate status updated to ${newStatus}.`, 'success');
      if (selectedJobId) handleLoadShortlist(selectedJobId);
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to update shortlist status.', 'error');
    }
  };

  // --- Interview Handlers ---
  const handleGenerateInterview = async (formData) => {
    try {
      setIsLoading(true);
      const res = await api.generateInterview(formData);
      showToast(`Interview invitation drafted for "${res.candidate_name}".`, 'success');
      setInterviewModal({ isOpen: false, candidateId: null, jobId: null });
      setActiveTab('interviews');
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to generate interview invitation.', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendInterview = async (interviewId) => {
    if (!interviewId) return;
    try {
      const res = await api.sendInterview(interviewId);
      if (res.sent) {
        showToast(`Interview invitation dispatched to ${res.email}.`, 'success');
      } else {
        showToast(res.message || 'Invitation saved as DRAFT (SMTP offline).', 'info');
      }
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Error sending invitation.', 'error');
    }
  };

  const handleUpdateInterview = async (interviewId, data) => {
    if (!interviewId) return;
    try {
      await api.updateInterview(interviewId, data);
      showToast('Interview details updated.', 'success');
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to update interview.', 'error');
    }
  };

  const handleDeleteInterview = async (interviewId) => {
    if (!interviewId) return;
    try {
      await api.deleteInterview(interviewId);
      showToast('Interview record removed.', 'info');
      refreshAllData();
    } catch (err) {
      showToast(err.message || 'Failed to delete interview.', 'error');
    }
  };

  // --- Seed Demo Data ---
  const handleSeedDemo = async () => {
    try {
      setIsSeeding(true);
      const res = await api.seedDemoData();
      showToast('Demo data seeded: Python Backend Developer & Ajay Kumar.', 'success');
      await refreshAllData();
      if (res.job?.id) {
        setSelectedJobId(res.job.id);
      }
    } catch (err) {
      showToast(err.message || 'Failed to seed demo data.', 'error');
    } finally {
      setIsSeeding(false);
    }
  };

  return (
    <div className="app-container">
      {/* Toast Notification Stack */}
      <div className="toast-container">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.type}`}>
            {t.type === 'success' && <CheckCircle2 size={18} />}
            {t.type === 'error' && <AlertCircle size={18} />}
            {t.type === 'info' && <Info size={18} />}
            <span>{t.message}</span>
          </div>
        ))}
      </div>

      {/* Persistent Left Sidebar */}
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} stats={stats} />

      {/* Main App Canvas */}
      <div className="main-wrapper">
        <Header
          activeTab={activeTab}
          onOpenJobModal={() => {
            setEditingJob(null);
            setIsJobModalOpen(true);
          }}
          onOpenUploadModal={() => setIsUploadModalOpen(true)}
          onSeedDemo={handleSeedDemo}
          isSeeding={isSeeding}
        />

        <main className="content-body">
          {activeTab === 'dashboard' && (
            <Dashboard
              stats={stats}
              loading={isLoading}
              onNavigate={setActiveTab}
              onOpenJobModal={() => {
                setEditingJob(null);
                setIsJobModalOpen(true);
              }}
              onOpenUploadModal={() => setIsUploadModalOpen(true)}
            />
          )}

          {activeTab === 'jobs' && (
            <JobList
              jobs={jobs}
              loading={isLoading}
              onOpenCreate={() => {
                setEditingJob(null);
                setIsJobModalOpen(true);
              }}
              onSelectJob={(job) => setInspectingJob(job)}
              onEditJob={(job) => {
                setEditingJob(job);
                setIsJobModalOpen(true);
              }}
              onDeleteJob={handleDeleteJob}
              onRunMatching={handleRunMatching}
            />
          )}

          {activeTab === 'candidates' && (
            <CandidateList
              candidates={candidates}
              loading={isLoading}
              onOpenUpload={() => setIsUploadModalOpen(true)}
              onSelectCandidate={(cand) => setInspectingCandidate(cand)}
              onDeleteCandidate={handleDeleteCandidate}
            />
          )}

          {activeTab === 'matching' && (
            <MatchingResults
              jobs={jobs}
              selectedJobId={selectedJobId}
              onSelectJobId={handleSelectJobForMatching}
              matchData={matchData}
              onRunMatch={handleRunMatching}
              onCreateShortlist={handleCreateShortlist}
              onOpenInterview={(candId, jobId) => {
                setInterviewModal({ isOpen: true, candidateId: candId, jobId });
                setActiveTab('interviews');
              }}
              isLoading={isMatching}
            />
          )}

          {activeTab === 'shortlist' && (
            <Shortlist
              jobs={jobs}
              selectedJobId={selectedJobId}
              onSelectJobId={(id) => {
                setSelectedJobId(id);
                handleLoadShortlist(id);
              }}
              shortlistData={shortlistData}
              onLoadShortlist={handleLoadShortlist}
              onCreateShortlist={handleCreateShortlist}
              onUpdateStatus={handleUpdateShortlistStatus}
              onOpenCandidate={(cand) => setInspectingCandidate(cand)}
              onOpenInterview={(candId, jobId) => {
                setInterviewModal({ isOpen: true, candidateId: candId, jobId });
                setActiveTab('interviews');
              }}
              isLoading={isLoading}
            />
          )}

          {activeTab === 'interviews' && (
            <InterviewManager
              interviews={interviews}
              candidates={candidates}
              jobs={jobs}
              loading={isLoading}
              onGenerateInterview={handleGenerateInterview}
              onSendInterview={handleSendInterview}
              onUpdateInterview={handleUpdateInterview}
              onDeleteInterview={handleDeleteInterview}
              modalState={interviewModal}
              onCloseModal={(closeAll) => {
                if (closeAll) {
                  setInterviewModal({ isOpen: false, candidateId: null, jobId: null });
                } else {
                  setInterviewModal({ isOpen: true, candidateId: null, jobId: null });
                }
              }}
              isSubmitting={isLoading}
            />
          )}
        </main>
      </div>

      {/* Global Modals */}
      <JobForm
        isOpen={isJobModalOpen}
        onClose={() => {
          setIsJobModalOpen(false);
          setEditingJob(null);
        }}
        onSubmit={handleSaveJob}
        initialData={editingJob}
        isSaving={isSavingJob}
      />

      <JobDetails
        isOpen={!!inspectingJob}
        onClose={() => setInspectingJob(null)}
        job={inspectingJob}
        onRunMatching={handleRunMatching}
      />

      <CVUpload
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onUploadSingle={handleUploadSingleCV}
        onUploadBatch={handleUploadBatchCV}
        isUploading={isUploading}
      />

      <CandidateDetails
        isOpen={!!inspectingCandidate}
        onClose={() => setInspectingCandidate(null)}
        candidate={inspectingCandidate}
      />
    </div>
  );
}
