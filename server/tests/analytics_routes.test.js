import { test, describe, it, before, after } from "node:test";
import assert from "node:assert/strict";
import express from "express";
import http from "node:http";
import complaintRoutes from "../src/routes/complaintRoutes.js";

describe("Analytics Route RBAC & Authorization Tests", () => {
  let app;
  let server;
  let port;

  before((_, done) => {
    app = express();
    app.use(express.json());
    app.use("/api/complaints", complaintRoutes);

    server = http.createServer(app);
    server.listen(0, "127.0.0.1", () => {
      port = server.address().port;
      done();
    });
  });

  after((_, done) => {
    server.close(done);
  });

  it("should deny unauthenticated requests to /api/complaints/analytics with 401", async () => {
    const res = await fetch(`http://127.0.0.1:${port}/api/complaints/analytics`);
    assert.equal(res.status, 401);
    const data = await res.json();
    assert.equal(data.message, "Authentication required");
  });

  it("should deny requests with invalid Bearer token with 401", async () => {
    const res = await fetch(`http://127.0.0.1:${port}/api/complaints/analytics`, {
      headers: { Authorization: "Bearer invalid.fake.token" }
    });
    assert.equal(res.status, 401);
    const data = await res.json();
    assert.equal(data.message, "Invalid or expired token");
  });
});
