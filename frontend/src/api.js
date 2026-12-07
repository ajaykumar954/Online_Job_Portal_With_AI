const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL !== undefined
    ? import.meta.env.VITE_API_BASE_URL
    : import.meta.env.DEV
      ? "http://localhost:8000"
      : "";

/**
 * Custom request wrapper providing consistent error handling,
 * header management, and response JSON parsing.
 */
async function request(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  
  const headers = {
    ...(options.headers || {}),
  };

  // Only set Content-Type to JSON if body is not FormData
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  try {
    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      let errorDetail = `Request failed with status ${response.status}`;
      try {
        const errJson = await response.json();
        errorDetail = errJson.detail || errJson.message || JSON.stringify(errJson);
      } catch (e) {
        errorDetail = response.statusText || errorDetail;
      }
      console.error(`[API Error] ${options.method || "GET"} ${url} ->`, errorDetail);
      throw new Error(errorDetail);
    }

    return await response.json();
  } catch (error) {
    console.error(`[Network/API Error] ${options.method || "GET"} ${url} ->`, error);
    throw error;
  }
}

// --- Dashboard ---
export async function getDashboardStats() {
  return await request("/dashboard/stats");
}

// --- Job Descriptions ---
export async function getJobs() {
  return await request("/job-descriptions/");
}

export async function getJob(id) {
  if (!id) {
    throw new Error("Invalid job ID provided.");
  }
  return await request(`/job-descriptions/${id}`);
}

export async function createJob(data) {
  return await request("/job-descriptions/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateJob(id, data) {
  if (!id) {
    throw new Error("Invalid job ID provided.");
  }
  return await request(`/job-descriptions/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function deleteJob(id) {
  if (!id) {
    throw new Error("Invalid job ID provided.");
  }
  return await request(`/job-descriptions/${id}`, {
    method: "DELETE",
  });
}

export async function uploadJobFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  return await request("/job-descriptions/upload", {
    method: "POST",
    body: formData,
  });
}

export async function seedDemoData() {
  return await request("/job-descriptions/seed-demo", {
    method: "POST",
  });
}

// --- Candidates ---
export async function getCandidates(statusFilter = null) {
  const query = statusFilter ? `?status_filter=${encodeURIComponent(statusFilter)}` : "";
  return await request(`/candidates/${query}`);
}

export async function getCandidate(id) {
  if (!id) {
    throw new Error("Invalid candidate ID provided.");
  }
  return await request(`/candidates/${id}`);
}

export async function uploadCV(file) {
  const formData = new FormData();
  formData.append("file", file);
  return await request("/candidates/upload-cv", {
    method: "POST",
    body: formData,
  });
}

export async function batchUploadCV(files) {
  const formData = new FormData();
  for (let i = 0; i < files.length; i++) {
    formData.append("files", files[i]);
  }
  return await request("/candidates/batch-upload", {
    method: "POST",
    body: formData,
  });
}

export async function deleteCandidate(id) {
  if (!id) {
    throw new Error("Invalid candidate ID provided.");
  }
  return await request(`/candidates/${id}`, {
    method: "DELETE",
  });
}

// --- AI Matching ---
export async function matchJob(jobId) {
  if (!jobId) {
    throw new Error("Invalid job ID provided.");
  }
  return await request(`/matching/match-job/${jobId}`, {
    method: "POST",
  });
}

export async function matchCandidate(candidateId) {
  if (!candidateId) {
    throw new Error("Invalid candidate ID provided.");
  }
  return await request(`/matching/match-candidate/${candidateId}`, {
    method: "POST",
  });
}

export async function getMatchResults(jobId) {
  if (!jobId) {
    throw new Error("Invalid job ID provided.");
  }
  return await request(`/matching/results/${jobId}`);
}

// --- Shortlisting ---
export async function createShortlist(jobId, criteria = {}) {
  if (!jobId) {
    throw new Error("Invalid job ID provided.");
  }
  return await request(`/shortlisting/${jobId}`, {
    method: "POST",
    body: JSON.stringify(criteria),
  });
}

export async function getShortlist(jobId) {
  if (!jobId) {
    throw new Error("Invalid job ID provided.");
  }
  return await request(`/shortlisting/${jobId}`);
}

export async function updateShortlist(id, data) {
  if (!id) {
    throw new Error("Invalid shortlist ID provided.");
  }
  return await request(`/shortlisting/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function deleteShortlist(id) {
  if (!id) {
    throw new Error("Invalid shortlist ID provided.");
  }
  return await request(`/shortlisting/${id}`, {
    method: "DELETE",
  });
}

// --- Interviews ---
export async function getInterviews() {
  return await request("/interviews/");
}

export async function getInterview(id) {
  if (!id) {
    throw new Error("Invalid interview ID provided.");
  }
  return await request(`/interviews/${id}`);
}

export async function generateInterview(data) {
  return await request("/interviews/generate", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function sendInterview(id) {
  if (!id) {
    throw new Error("Invalid interview ID provided.");
  }
  return await request(`/interviews/send/${id}`, {
    method: "POST",
  });
}

export async function updateInterview(id, data) {
  if (!id) {
    throw new Error("Invalid interview ID provided.");
  }
  return await request(`/interviews/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function deleteInterview(id) {
  if (!id) {
    throw new Error("Invalid interview ID provided.");
  }
  return await request(`/interviews/${id}`, {
    method: "DELETE",
  });
}
