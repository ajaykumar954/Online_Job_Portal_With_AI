const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL !== undefined
    ? import.meta.env.VITE_API_BASE_URL
    : import.meta.env.DEV
      ? "http://localhost:8000"
      : "";

const TOKEN_STORAGE_KEY = "recruitiq_access_token";

export function getAuthToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setAuthToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function clearAuthToken() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export function getAuthFileUrl(endpoint) {
  const token = getAuthToken();
  const sep = endpoint.includes("?") ? "&" : "?";
  return `${API_BASE_URL}${endpoint}${token ? `${sep}token=${encodeURIComponent(token)}` : ""}`;
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const token = getAuthToken();

  const headers = {
    ...(options.headers || {}),
  };

  if (token && !headers["Authorization"]) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errorDetail = `Request failed with status ${response.status}`;
    try {
      const errJson = await response.json();
      if (Array.isArray(errJson.detail)) {
        errorDetail = errJson.detail.map((e) => e.msg || JSON.stringify(e)).join("; ");
      } else {
        errorDetail = errJson.detail || errJson.message || JSON.stringify(errJson);
      }
    } catch {
      errorDetail = response.statusText || errorDetail;
    }
    const err = new Error(errorDetail);
    err.status = response.status;
    throw err;
  }

  if (response.status === 204) return null;
  return await response.json();
}

// ============================================================================
// Authentication
// ============================================================================
export const registerCandidate = (data) =>
  request("/auth/candidate/register", { method: "POST", body: JSON.stringify(data) });

export const loginCandidate = (data) =>
  request("/auth/candidate/login", { method: "POST", body: JSON.stringify(data) });

export const registerRecruiter = (data) =>
  request("/auth/recruiter/register", { method: "POST", body: JSON.stringify(data) });

export const loginRecruiter = (data) =>
  request("/auth/recruiter/login", { method: "POST", body: JSON.stringify(data) });

export const forgotPassword = (email) =>
  request("/auth/forgot-password", { method: "POST", body: JSON.stringify({ email }) });

export const resetPassword = (data) =>
  request("/auth/reset-password", { method: "POST", body: JSON.stringify(data) });

export const logoutUser = () => request("/auth/logout", { method: "POST" });

export const getMe = () => request("/auth/me");

export const updateAccountSettings = (data) =>
  request("/auth/settings", { method: "PUT", body: JSON.stringify(data) });

// ============================================================================
// Job Discovery (Public / Candidate-Aware)
// ============================================================================
export function discoverJobs(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && String(v).trim() !== "" && v !== "ALL" && v !== "all") {
      qs.set(k, String(v));
    }
  });
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return request(`/jobs/discover${suffix}`);
}

export const getJobDetail = (jobId) => request(`/jobs/${jobId}/detail`);

// ============================================================================
// Candidate (Job Seeker) Portal
// ============================================================================
export const getCandidateDashboard = () => request("/candidate/dashboard");
export const getCandidateProfile = () => request("/candidate/profile");
export const updateCandidateProfile = (data) =>
  request("/candidate/profile", { method: "PUT", body: JSON.stringify(data) });

export const getRecommendedJobs = () => request("/candidate/recommendations");
export const getSavedJobs = () => request("/candidate/saved-jobs");
export const saveJob = (jobId) => request(`/candidate/saved-jobs/${jobId}`, { method: "POST" });
export const unsaveJob = (jobId) => request(`/candidate/saved-jobs/${jobId}`, { method: "DELETE" });

export const getResumes = () => request("/candidate/resumes");
export const uploadResume = (file) => {
  const formData = new FormData();
  formData.append("file", file);
  return request("/candidate/resumes", { method: "POST", body: formData });
};
export const updateResumeParsed = (resumeId, data) =>
  request(`/candidate/resumes/${resumeId}`, { method: "PUT", body: JSON.stringify(data) });
export const setPrimaryResume = (resumeId) =>
  request(`/candidate/resumes/${resumeId}/set-primary`, { method: "POST" });
export const replaceResumeFile = (resumeId, file) => {
  const formData = new FormData();
  formData.append("file", file);
  return request(`/candidate/resumes/${resumeId}/replace`, { method: "PUT", body: formData });
};
export const deleteResume = (resumeId) =>
  request(`/candidate/resumes/${resumeId}`, { method: "DELETE" });
export const getResumePreviewText = (resumeId) =>
  request(`/candidate/resumes/${resumeId}/preview-text`);

export const applyToJob = (data) =>
  request("/candidate/applications", { method: "POST", body: JSON.stringify(data) });
export const getMyApplications = () => request("/candidate/applications");
export const getMyApplicationDetail = (appId) => request(`/candidate/applications/${appId}`);
export const withdrawApplication = (appId) =>
  request(`/candidate/applications/${appId}/withdraw`, { method: "POST" });
export const getApplicationResumePreviewText = (appId) =>
  request(`/candidate/applications/${appId}/resume/preview-text`);
export const respondToInterview = (interviewId, data) =>
  request(`/candidate/interviews/${interviewId}/respond`, { method: "POST", body: JSON.stringify(data) });

// ============================================================================
// Recruiter Portal
// ============================================================================
export const getRecruiterDashboard = () => request("/recruiter/dashboard");
export const getRecruiterProfile = () => request("/recruiter/profile");
export const updateRecruiterProfile = (data) =>
  request("/recruiter/profile", { method: "PUT", body: JSON.stringify(data) });

export const getRecruiterJobs = () => request("/recruiter/jobs");
export const createRecruiterJob = (data) =>
  request("/recruiter/jobs", { method: "POST", body: JSON.stringify(data) });
export const updateRecruiterJob = (jobId, data) =>
  request(`/recruiter/jobs/${jobId}`, { method: "PUT", body: JSON.stringify(data) });
export const toggleRecruiterJobStatus = (jobId, status) =>
  request(`/recruiter/jobs/${jobId}/status?status=${encodeURIComponent(status)}`, { method: "PATCH" });
export const deleteRecruiterJob = (jobId) =>
  request(`/recruiter/jobs/${jobId}`, { method: "DELETE" });

export function getRecruiterApplicants(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && String(v).trim() !== "" && v !== "ALL") {
      qs.set(k, String(v));
    }
  });
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return request(`/recruiter/applicants${suffix}`);
}
export const getRecruiterApplicantDetail = (appId, markUnderReview = false) =>
  request(`/recruiter/applications/${appId}?mark_under_review=${markUnderReview}`);
export const updateApplicationStatus = (appId, data) =>
  request(`/recruiter/applications/${appId}/status`, { method: "PATCH", body: JSON.stringify(data) });
export const bulkShortlistApplicants = (data) =>
  request("/recruiter/applications/bulk-shortlist", { method: "POST", body: JSON.stringify(data) });
export const addApplicationNote = (appId, note) =>
  request(`/recruiter/applications/${appId}/notes`, { method: "POST", body: JSON.stringify({ note }) });
export const getRecruiterApplicantResumePreviewText = (appId) =>
  request(`/recruiter/applications/${appId}/resume/preview-text`);

export const getRecruiterInterviews = () => request("/recruiter/interviews");
export const scheduleApplicantInterview = (data) =>
  request("/recruiter/interviews", { method: "POST", body: JSON.stringify(data) });
export const sendRecruiterInterview = (interviewId) =>
  request(`/recruiter/interviews/${interviewId}/send`, { method: "POST" });
export const updateRecruiterInterview = (interviewId, data) =>
  request(`/recruiter/interviews/${interviewId}`, { method: "PUT", body: JSON.stringify(data) });
export const deleteRecruiterInterview = (interviewId) =>
  request(`/recruiter/interviews/${interviewId}`, { method: "DELETE" });

// ============================================================================
// Notifications
// ============================================================================
export const getNotifications = () => request("/notifications/");
export const markNotificationRead = (id) =>
  request(`/notifications/${id}/read`, { method: "POST" });
export const markAllNotificationsRead = () =>
  request("/notifications/read-all", { method: "POST" });

// ============================================================================
// Legacy Recruiter Utility Endpoints (Preserved for compatibility)
// ============================================================================
export const seedDemoData = () => request("/job-descriptions/seed-demo", { method: "POST" });
