import type { LifecycleItem, LifecycleKind, Recurrence } from "../types";
import { jsonRequest, download, API_PREFIX } from "./client";

export const lifecycleApi = {
  createLifecycle: (
    organizationId: string,
    contractId: string,
    payload: {
      kind: LifecycleKind;
      title: string;
      description?: string;
      amount?: string;
      due_at: string;
      owner_user_id?: string | null;
      reminder_days?: number;
      recurrence?: Recurrence;
    },
  ) =>
    jsonRequest<LifecycleItem>(
      `/organizations/${organizationId}/contracts/${contractId}/lifecycle`,
      "POST",
      payload,
    ),
  updateLifecycle: (
    organizationId: string,
    itemId: string,
    payload: Partial<{
      title: string;
      description: string;
      amount: string;
      due_at: string;
      owner_user_id: string | null;
      reminder_days: number;
      recurrence: Recurrence;
      status: "active" | "completed" | "cancelled";
    }>,
  ) =>
    jsonRequest<LifecycleItem>(
      `/organizations/${organizationId}/lifecycle/${itemId}`,
      "PATCH",
      payload,
    ),
  downloadCalendarExport: (organizationId: string) =>
    download(
      `${API_PREFIX}/organizations/${organizationId}/calendar.ics`,
      "lenslayer-calendar.ics",
    ),
};
