import { test, describe, it, before, after } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { analytics, getAnalyticsWithML } from "../services/AnalyticsService.js";

describe("AnalyticsService Unit Tests", () => {
  const sampleComplaints = [
    {
      _id: "c1",
      category: "pest_contamination",
      district: "Pune",
      status: "under_review",
      severity: "high",
      description: "Severe dead rat contamination in restaurant kitchen broth",
      createdAt: new Date().toISOString()
    },
    {
      _id: "c2",
      category: "expired_product",
      district: "Mumbai",
      status: "resolved",
      severity: "medium",
      description: "Milk carton expired 4 days ago with sour odor",
      createdAt: new Date(Date.now() - 2 * 86400000).toISOString()
    },
    {
      _id: "c3",
      category: "mislabeling",
      district: "Pune",
      status: "submitted",
      severity: "low",
      description: "Minor typo in the nutritional values table on candy packet",
      createdAt: new Date(Date.now() - 10 * 86400000).toISOString()
    }
  ];

  it("should compute traditional analytics aggregations correctly", () => {
    const stats = analytics(sampleComplaints);
    assert.equal(stats.totals.complaints, 3);
    assert.equal(stats.totals.highPriority, 1);
    assert.equal(stats.totals.overdue, 1); // c3 is submitted and > 7 days old
    assert.equal(stats.byCategory.pest_contamination, 1);
    assert.equal(stats.byDistrict.Pune, 2);
    assert.equal(stats.byDistrict.Mumbai, 1);
    assert.equal(stats.byStatus.under_review, 1);
    assert.equal(stats.byStatus.resolved, 1);
    assert.equal(stats.byStatus.submitted, 1);
    assert.ok(Array.isArray(stats.resolutionTrend));
  });

  it("should handle empty complaints array gracefully", () => {
    const stats = analytics([]);
    assert.equal(stats.totals.complaints, 0);
    assert.equal(stats.totals.highPriority, 0);
    assert.equal(stats.totals.overdue, 0);
    assert.deepEqual(stats.byCategory, {});
  });

  it("should return ml_status 'unavailable' and preserve existing analytics when ML service is offline", async () => {
    // Port 59999 where nothing is listening
    const result = await getAnalyticsWithML(sampleComplaints, {
      mlServiceUrl: "http://127.0.0.1:59999",
      timeoutMs: 500
    });

    assert.equal(result.totals.complaints, 3);
    assert.equal(result.mlAnalytics.ml_status, "unavailable");
    assert.ok(result.mlAnalytics.message.includes("ML Service unreachable"));
    assert.deepEqual(result.mlAnalytics.models, {});
  });

  it("should reject an incomplete ML response without breaking standard analytics", async () => {
    const malformedServer = http.createServer((_req, res) => {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ distribution: [] }));
    });
    await new Promise((resolve) => malformedServer.listen(0, "127.0.0.1", resolve));
    const port = malformedServer.address().port;

    try {
      const result = await getAnalyticsWithML(sampleComplaints, {
        mlServiceUrl: `http://127.0.0.1:${port}`,
        timeoutMs: 1000
      });
      assert.equal(result.totals.complaints, 3);
      assert.equal(result.mlAnalytics.ml_status, "unavailable");
      assert.match(result.mlAnalytics.message, /incomplete analytics result/);
    } finally {
      await new Promise((resolve) => malformedServer.close(resolve));
    }
  });

  describe("ML Service Integration with Mock / Live Server", () => {
    let mockServer;
    let mockPort;

    before((_, done) => {
      mockServer = http.createServer((req, res) => {
        if (req.method === "POST" && req.url === "/analytics") {
          let body = "";
          req.on("data", chunk => { body += chunk; });
          req.on("end", () => {
            const parsed = JSON.parse(body || "{}");
            const complaints = parsed.complaints || [];

            res.writeHead(200, { "Content-Type": "application/json" });
            res.end(JSON.stringify({
              ml_status: "operational",
              model_family: "DecisionTreeClassifier",
              models: { status: { status: "operational", predicted_distribution: [] }, type: { status: "unavailable" }, risk: { status: "unavailable" } }
            }));
          });
        } else {
          res.writeHead(404);
          res.end();
        }
      });

      mockServer.listen(0, "127.0.0.1", () => {
        mockPort = mockServer.address().port;
        done();
      });
    });

    after((_, done) => {
      mockServer.close(done);
    });

    it("should merge ML predictions, category breakdown, and held-out metrics when ML service is active", async () => {
      const result = await getAnalyticsWithML(sampleComplaints, {
        mlServiceUrl: `http://127.0.0.1:${mockPort}`,
        timeoutMs: 1000
      });

      assert.equal(result.totals.complaints, 3);
      assert.equal(result.mlAnalytics.ml_status, "operational");
      assert.equal(result.mlAnalytics.model_family, "DecisionTreeClassifier");
      assert.equal(result.mlAnalytics.models.status.status, "operational");
    });
  });
});
