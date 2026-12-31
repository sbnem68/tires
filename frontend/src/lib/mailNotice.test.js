import { acceptedByProvider, declineSentNotice, welcomeSentNotice } from "@/lib/mailNotice";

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
  expect(notice).toContain("queued; delivery is not confirmed");
  expect(notice).toContain("scheduler to be running");
  expect(notice).not.toContain("accepted the link");
});

test("a console send is never described as delivered", () => {
  expect(acceptedByProvider("console")).toBe(false);
  const notice = welcomeSentNotice({ to: "counter@example.test", transport: "console" });
  expect(notice).toContain("inbox delivery is not confirmed");
  expect(notice).not.toContain("accepted the link");
});

test("a queued decline says the shop has not been reached, not that it was told", () => {
  const notice = declineSentNotice({
    to: "samira@example.test", status: "queued", transport: "resend",
  });
  expect(notice).toContain("delivery is not confirmed");
  expect(notice).toContain("has not been reached yet");
  expect(notice).not.toContain("accepted the note");
});

test("a failed decline does not promise a retry it will not get", () => {
  const notice = declineSentNotice({
    to: "samira@example.test", status: "failed", transport: "resend",
  });
  expect(notice).toContain("will not retry");
  expect(notice).toContain("has not been told");
});

test("an accepted decline is not described as inbox delivery", () => {
  const notice = declineSentNotice({ to: "samira@example.test", transport: "resend" });
  expect(notice).toContain("Inbox delivery is not confirmed");
});

test("a failed welcome attempt is not called accepted merely because its transport is real", () => {
  // The transport name says what would have carried it, not that the provider took it.
  const notice = welcomeSentNotice({ to: "counter@example.test", status: "failed", transport: "smtp" });
  expect(notice).toContain("not accepted for delivery");
  expect(notice).not.toContain("provider accepted");
});
