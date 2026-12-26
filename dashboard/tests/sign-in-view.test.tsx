import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn() }) }));

import { SignInView } from "@/features/auth/views/sign-in-view";

describe("SignInView", () => {
  it("renders the form and validates on submit without calling the network", async () => {
    render(<SignInView />);
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
  });
});
