import type {
  Notification,
  ReportOverview,
  ReportRange,
} from "../types";
import { request, download, API_PREFIX } from "./client";

export const governanceApi = {
  notifications: (organizationId: string) =>
    request<Notification[]>(`/organizations/${organizationId}/notifications`),
  markNotificationRead: (organizationId: string, notificationId: string) =>
    request<Notification>(
      `/organizations/${organizationId}/notifications/${notificationId}/read`,
      { method: "PATCH" },
    ),
  markAllNotificationsRead: (organizationId: string) =>
    request<void>(`/organizations/${organizationId}/notifications/read-all`, {
      method: "POST",
    }),
  reportOverview: (organizationId: string, range: ReportRange) =>
    request<ReportOverview>(
      `/organizations/${organizationId}/reports/overview?range=${range}`,
    ),
  downloadReportExport: (organizationId: string, range: ReportRange) =>
    download(
      `${API_PREFIX}/organizations/${organizationId}/reports/export?range=${range}`,
      `lenslayer-report-${range}.csv`,
    ),
};
