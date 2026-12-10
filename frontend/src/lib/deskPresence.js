import { readAdminSession } from "@/lib/adminSession";

/**
 * Whether this browser tab holds a desk (admin) session.
 *
 * Used only to decide whether the staging review tools are drawn. It is a presentation choice, not a
 * permission: every admin route still checks the token server-side, and the review tools themselves
 * only change what this one tab displays. A member of the public on the staging host never sees the
 * "Staging · internal review tools" bar, and a `?preview_state=` link cannot change what they are
 * shown, because neither applies without a desk sign-in in this tab (AG-0115).
 */
export const hasDeskSession = () => Boolean(readAdminSession());
