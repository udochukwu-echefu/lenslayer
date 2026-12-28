import type {
  TaskCreate,
  TaskUpdate,
  WorkflowTask,
} from "../types";
import { jsonRequest } from "./client";

export const tasksApi = {
  createTask: (organizationId: string, payload: TaskCreate) =>
    jsonRequest<WorkflowTask>(
      `/organizations/${organizationId}/tasks`,
      "POST",
      payload,
    ),
  updateTask: (organizationId: string, taskId: string, payload: TaskUpdate) =>
    jsonRequest<WorkflowTask>(
      `/organizations/${organizationId}/tasks/${taskId}`,
      "PATCH",
      payload,
    ),
};
