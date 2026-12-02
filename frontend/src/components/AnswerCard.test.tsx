import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { AnswerCard } from "./AnswerCard";

describe("AnswerCard", () => {
  it("shows a refusal without citation chips", () => {
    render(
      <AnswerCard
        question="What is the capital of Japan?"
        answer={{ answer: "Not covered.", refused: true, citations: [] }}
      />,
    );
    expect(screen.getByTestId("answer-card")).toHaveAttribute("data-refused", "true");
    expect(screen.getByText(/not in your documents/i)).toBeInTheDocument();
    expect(screen.queryAllByRole("button", { name: /p\. \d+/ })).toHaveLength(0);
  });

  it("shows one chip per citation and reveals the quote on click", async () => {
    render(
      <AnswerCard
        question="Fee?"
        answer={{
          answer: "The fee is 50 pesos.",
          refused: false,
          citations: [
            { document_id: "d1", document_name: "Guide.pdf", page: 4, quote: "fee is 50 pesos" },
            { document_id: "d1", document_name: "Guide.pdf", page: 7, quote: "paid at the cashier" },
          ],
        }}
      />,
    );
    const chips = screen.getAllByRole("button", { name: /Guide\.pdf · p\. \d+/ });
    expect(chips).toHaveLength(2);
    expect(screen.queryByText(/paid at the cashier/)).not.toBeInTheDocument();
    await userEvent.click(chips[1]);
    expect(screen.getByText(/paid at the cashier/)).toBeInTheDocument();
  });
});
