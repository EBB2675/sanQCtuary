import { render, screen } from "@testing-library/react";
import { AppProviders } from "../app/AppProviders";

it("renders home title", () => {
  render(
    <AppProviders />
  );
  expect(screen.getByText(/Active Space Studio/i)).toBeInTheDocument();
});
