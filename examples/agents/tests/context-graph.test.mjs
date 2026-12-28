import assert from "node:assert/strict";
import { test } from "node:test";
import { LensLayerClient } from "../../../sdk/dist/index.js";
import { submitContextGraph } from "../context-graph.mjs";
import { graphInput, contextGrants, graphReadback } from "../../../sdk/tests/graph-fixtures.mjs";

test("source-installed graph example submits/replays unchanged graph and original action readback, never inserts actions", async () => {
  const paths = [], payloads = [];
  const client = new LensLayerClient({ baseUrl: "https://fixture.example.test", token: "ll_agent_synthetic_example_graph", fetch: async (url, init) => {
    paths.push([init.method, new URL(url).pathname]);
    if (url.endsWith("/tools")) return Response.json(contextGrants);
    if (url.endsWith("/workflow-graphs")) { payloads.push(init.body); return Response.json({ id: graphReadback.run_id, status: "awaiting_approval" }); }
    assert.ok(url.endsWith("/graph")); return Response.json(graphReadback);
  } });
  const original = await submitContextGraph(client, graphInput);
  const replay = await submitContextGraph(client, graphInput);
  assert.deepEqual(original.graph.nodes, replay.graph.nodes);
  assert.deepEqual(payloads.map((body) => JSON.parse(body)), [graphInput, graphInput]);
  const submission = [["GET", "/api/v1/agent/tools"], ["POST", "/api/v1/agent/workflow-graphs"],
    ["GET", "/api/v1/agent/tools"], ["GET", "/api/v1/agent/runs/graph-run/graph"]];
  assert.deepEqual(paths, [...submission, ...submission]);
});
