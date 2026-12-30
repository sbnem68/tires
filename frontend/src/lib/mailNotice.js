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
    return `The link for ${to} is queued and will be retried automatically. Share it securely if the shop needs it before the email arrives.`;
  }
  return acceptedByProvider(sent?.transport)
    ? `The mail provider accepted the link for ${to}. Ask the shop to confirm it arrived.`
    : `The email for ${to} was recorded using ${sent?.transport || "an unknown transport"}; inbox delivery is not confirmed. Check email settings or share the link securely.`;
};
