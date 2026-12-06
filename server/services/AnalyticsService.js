export function analytics(complaints) {
  const group = (key) => complaints.reduce((acc, c) => {
    const value = c[key] || "Unassigned";
    acc[value] = (acc[value] || 0) + 1;
    return acc;
  }, {});

  return {
    totals: {
      complaints: complaints.length,
      highPriority: complaints.filter((c) => c.severity === "high").length,
      overdue: complaints.filter((c) => ["submitted", "under_review"].includes(c.status) && Date.now() - new Date(c.createdAt).getTime() > 7 * 24 * 60 * 60 * 1000).length
    },
    byCategory: group("category"),
    byDistrict: group("district"),
    byStatus: group("status"),
    byPriority: group("severity"),
    resolutionTrend: [5, 4.7, 4.2, 4.4, 3.9, 4.1]
  };
}
/**
 * Fetches analytics combined with ML severity predictions.
 * If the Python ML service is unreachable, gracefully returns standard analytics
 * with mlAnalytics marked as 'unavailable', preserving full platform uptime.
 */
export async function getAnalyticsWithML(complaints = [], options = {}) {
  const baseStats = analytics(complaints);
  const mlServiceUrl = (options.mlServiceUrl || process.env.ML_SERVICE_URL || "http://127.0.0.1:8000")
    .replace(/\/+$/, "");
  // A hosted ML service can take tens of seconds to wake after idling. Keep
  // the API available by falling back only after a realistic cold-start wait.
  const configuredTimeout = Number.parseInt(process.env.ML_SERVICE_TIMEOUT_MS || "60000", 10);
  const timeoutMs = options.timeoutMs || (Number.isFinite(configuredTimeout) && configuredTimeout > 0
    ? configuredTimeout
    : 60000);

  // Sanitize complaints payload: only send non-PII fields to ML service
  const mlPayload = {
    complaints: complaints.map((c) => ({
      id: String(c._id || c.id || ""),
      category: c.category || "other",
      description: c.description || "",
      district: c.district || "",
      status: c.status || "",
      createdAt: c.createdAt || null
    }))
  };

  let mlAnalytics = {
    ml_status: "unavailable",
    model_family: "DecisionTreeClassifier",
    message: "Decision Tree analytics service is currently unavailable.",
    models: {}
  };

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetch(`${mlServiceUrl}/analytics`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(mlPayload),
        signal: controller.signal
      });

      if (response.ok) {
        const data = await response.json();
        // Treat a malformed upstream result as unavailable: never present an
        // unverified response as an operational model result.
        if (!data?.models || typeof data.models !== "object") {
          mlAnalytics.message = "ML Service returned an incomplete analytics result.";
        } else {
          mlAnalytics = { ...data };
        }
      } else {
        mlAnalytics.message = `ML Service responded with HTTP ${response.status}`;
      }
    } finally {
      clearTimeout(timeoutId);
    }
  } catch (err) {
    mlAnalytics.message = `ML Service unreachable (${err.name === "AbortError" ? "timed out" : err.message || "connection error"}).`;
  }

  return {
    ...baseStats,
    mlAnalytics
  };
}

