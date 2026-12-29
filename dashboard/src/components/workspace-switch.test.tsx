import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import ContractsPage from "@/app/(workspace)/contracts/page";
import NewContractPage from "@/app/(workspace)/contracts/new/page";
import PortfolioPage from "@/app/(workspace)/portfolio/page";
import TasksPage from "@/app/(workspace)/tasks/page";
import TeamPage from "@/app/(workspace)/team/page";
import { agentQueryWrapper } from "@/test/agent-query-wrapper";
import { api } from "@/lib/api";
import type { ContractCreated } from "@/lib/types";

const state = vi.hoisted(() => ({ id: "a", manager: true, push: vi.fn(), replace: vi.fn() }));
vi.mock("./workspace-provider", () => ({ useWorkspace: () => ({
  activeOrganization: { id: state.id }, canUpload: true, canManageTeam: state.manager,
  activeRole: state.manager ? "owner" : "reviewer", isDemo: false,
}) }));
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: state.push, replace: state.replace }),
  useSearchParams: () => new URLSearchParams("new=1&title=First+workspace"),
}));
vi.mock("@/lib/api", () => {
  const page = async () => ({ items: [], total: 0, offset: 0, limit: 25 });
  const invitation = { id: "invite", status: "pending", role: "viewer", email: "one@example.test" };
  return { api: {
    queryContracts: vi.fn(page), queryTasks: vi.fn(page), queryTaskCounts: vi.fn(async () => ({})),
    queryOverview: vi.fn(async () => ({ counts: { contracts: 1 } })),
    organizationSettings: vi.fn(async () => ({})), createContract: vi.fn(),
    members: vi.fn(async () => []), invitations: vi.fn(async () => [invitation]),
    createInvitation: vi.fn(async () => ({ invitation, token: "one-time" })), revokeInvitation: vi.fn(async () => undefined),
  } };
});
beforeEach(() => { vi.clearAllMocks(); state.id = "a"; state.manager = true; });

it.each([
  [ContractsPage, "Search contracts", api.queryContracts],
  [PortfolioPage, "Search contracts", api.queryContracts],
  [TasksPage, "Search tasks", api.queryTasks],
] as const)("clears the search and draft before %s fetches in the next workspace", async (Page, placeholder, query) => {
  const { rerender } = render(<Page />, { wrapper: agentQueryWrapper().Wrapper });
  const input = await screen.findByPlaceholderText(placeholder);
  expect(input).toHaveAttribute("maxlength", "200");
  fireEvent.change(input, { target: { value: "private text" } });
  if (Page === TasksPage) expect(screen.getByLabelText("Task")).toHaveValue("First workspace");
  if (Page === PortfolioPage) fireEvent.change(screen.getByLabelText("Portfolio question"), { target: { value: "private question" } });
  await waitFor(() => expect(query).toHaveBeenCalledWith("a", expect.objectContaining({ q: "private text" }), expect.anything()));
  state.id = "b";
  rerender(<Page />);
  expect(screen.getByPlaceholderText(placeholder)).toHaveValue("");
  expect(query).toHaveBeenCalledWith("b", expect.objectContaining({ q: "" }), expect.anything());
  expect(query).not.toHaveBeenCalledWith("b", expect.objectContaining({ q: "private text" }), expect.anything());
  if (Page === PortfolioPage) expect(screen.getByLabelText("Portfolio question")).toHaveValue("");
  if (Page === TasksPage) {
    expect(state.replace).toHaveBeenCalledWith("/tasks");
    fireEvent.click(screen.getByRole("button", { name: "New task" }));
    expect(screen.getByLabelText("Task")).toHaveValue("");
  }
});

it("drops selected files and ignores late upload navigation after switching workspaces", async () => {
  let finish!: (result: ContractCreated) => void;
  vi.mocked(api.createContract).mockReturnValueOnce(new Promise((resolve) => { finish = resolve; }));
  const { container, rerender } = render(<NewContractPage />, { wrapper: agentQueryWrapper().Wrapper });
  await screen.findByText("Choose file");
  fireEvent.change(container.querySelector('input[type=file]')!, { target: { files: [new File(["test"], "first.txt")] } });
  fireEvent.submit(container.querySelector("form")!);
  await waitFor(() => expect(api.createContract).toHaveBeenCalledWith("a", expect.any(FormData)));
  state.id = "b";
  rerender(<NewContractPage />);
  expect(await screen.findByRole("button", { name: "Start review" })).toBeDisabled();
  expect(screen.queryByText("first.txt")).toBeNull();
  await act(async () => finish({ contract: { id: "first", organization_id: "a" } } as ContractCreated));
  expect(state.push).not.toHaveBeenCalled();
});

it("clears the copy link on revoke and workspace switch", async () => {
  const { rerender } = render(<TeamPage />, { wrapper: agentQueryWrapper().Wrapper });
  fireEvent.change(await screen.findByLabelText("Work email"), { target: { value: "one@example.test" } });
  const create = screen.getByRole("button", { name: "Create secure invitation" });
  fireEvent.click(create);
  await screen.findByText("Copy link");
  fireEvent.click(screen.getByRole("button", { name: "Revoke" }));
  await waitFor(() => expect(screen.queryByText("Copy link")).toBeNull());
  fireEvent.click(create);
  await screen.findByText("Copy link");
  state.id = "b";
  rerender(<TeamPage />);
  await screen.findByLabelText("Work email");
  expect(screen.queryByText("Copy link")).toBeNull();
});

it("distinguishes pending and failed invitations from an empty list", async () => {
  let reject!: (error: Error) => void;
  vi.mocked(api.invitations).mockReturnValueOnce(new Promise((_, fail) => { reject = fail; }));
  render(<TeamPage />, { wrapper: agentQueryWrapper().Wrapper });
  await screen.findByText("Loading invitations…");
  await act(async () => reject(new Error("Invites failed")));
  await screen.findByText("Invites failed");
  expect(screen.queryByText("No outstanding invitations")).toBeNull();
});

it("describes a private reviewer without claiming the records are synthetic", async () => {
  state.manager = false;
  render(<TeamPage />, { wrapper: agentQueryWrapper().Wrapper });
  await screen.findByText("Reviewer access");
  expect(screen.queryByText(/synthetic/i)).toBeNull();
});
