/**
 * What an operator may say after asking the server to email a shop.
 *
 * A provider accepting a message is not the same as the shop receiving it, and a console or
 * unconfigured transport is not delivery at all. Every screen that sends a shop link has to say the
 * same true thing, so the sentence lives here rather than in four slightly different copies.
 */
export const REAL_MAIL_TRANSPORTS = ["smtp", "resend", "postmark"];

export const acceptedByProvider = (transport) => REAL_MAIL_TRANSPORTS.includes(transport);

export const welcomeSentNotice = (sent = {}, fallbackTo = "") => {
  const to = sent?.to || fallbackTo;
  // Queued is neither accepted nor failed: the message is committed and will be retried. Saying the
  // provider accepted it would be false, and telling the operator it failed would invite a duplicate
  // resend of a link that is already on its way.
  if (sent?.status === "queued") {
    // Retries are the scheduler's job, and the scheduler is not armed until its secrets exist. Promising
    // an automatic retry without saying what it depends on would be a promise about a clock nobody set.
    return `The link for ${to} is queued; delivery is not confirmed. Automatic retries require the outbox scheduler to be running. Share it securely if the shop needs it now.`;
  }
  if (sent?.status && sent.status !== "sent") {
    // A recorded attempt can fail while carrying a real transport name. Reading the transport first would
    // describe that as provider acceptance, which is the one thing it certainly is not.
    return `The email for ${to} was not accepted for delivery (${sent.status}). Check the outbox or share the link securely.`;
  }
  return acceptedByProvider(sent?.transport)
    ? `The mail provider accepted the link for ${to}. Ask the shop to confirm it arrived.`
    : `The email for ${to} was recorded using ${sent?.transport || "an unknown transport"}; inbox delivery is not confirmed. Check email settings or share the link securely.`;
};

export const declineSentNotice = (sent = {}, fallbackTo = "") => {
  const to = sent?.to || fallbackTo;
  // A declined application and a shop that knows it was declined are different states, and the
  // operator is the only person who can close that gap. So the sentence always says which one is true.
  if (sent?.status === "queued") {
    return `The note explaining the decision is queued for ${to}; delivery is not confirmed. Automatic retries require the outbox scheduler to be running. The application is declined; the shop has not been reached yet.`;
  }
  if (sent?.status === "failed") {
    return `The note explaining the decision did not send to ${to} and will not retry. The application is declined, but the shop has not been told.`;
  }
  return acceptedByProvider(sent?.transport)
    ? `The mail provider accepted the note for ${to}. Inbox delivery is not confirmed.`
    : `The note for ${to} was recorded using ${sent?.transport || "an unknown transport"}; inbox delivery is not confirmed. The application is declined either way.`;
};
