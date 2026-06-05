import { mockSteps } from "../data/mockTrajectory";

export async function runVisualAgentTask({ task }) {
  return {
    runId: `mock-${Date.now()}`,
    task,
    status: "success",
    source: "mock",
    steps: mockSteps,
  };
}
