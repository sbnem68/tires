import { acceptedByProvider, welcomeSentNotice } from "@/lib/mailNotice";

test("a provider acceptance is not described as inbox delivery", () => {
  expect(acceptedByProvider("resend")).toBe(true);
  expect(welcomeSentNotice({ to: "counter@example.test", transport: "resend" }))
    .toContain("Ask the shop to confirm it arrived");
});

test("a queued welcome is never described as accepted, even on a real transport", () => {
  // A queued row can carry the name of the transport that will try it. That is not acceptance.
  const notice = welcomeSentNotice({
    to: "counter@example.test", status: "queued", transport: "resend",
  });
  expect(notice).toContain("queued and will be retried");
  expect(notice).not.toContain("accepted the link");
});

test("a console send is never described as delivered", () => {
  expect(acceptedByProvider("console")).toBe(false);
  const notice = welcomeSentNotice({ to: "counter@example.test", transport: "console" });
  expect(notice).toContain("inbox delivery is not confirmed");
  expect(notice).not.toContain("accepted the link");
});
