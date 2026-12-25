/** Rules for passwords: long enough, and not one that everybody tries. Nothing about capitals, digits or signs. */
import { randomBytes } from "node:crypto";
import { base32 } from "./second.ts";

export const MIN_PASSWORD = 12, ONE_TIME_MS = 72 * 3600_000;
const COMMON = ["password", "passw0rd", "qwerty", "qwertyuiop", "letmein", "welcome", "iloveyou", "administrator", "contraseña", "oroneta", "asdfghjkl", "abcdefghijkl", "1234567890"];
/** Why a password is not good enough, ready to show, or null. */
export function weak(password: string, email: string): string | null {
  const p = password.normalize("NFKC"), low = p.toLowerCase();
  if ([...p].length < MIN_PASSWORD) return `Use ${MIN_PASSWORD} characters or more. A short sentence is fine.`;
  if (new Set(low).size < 5) return "That repeats the same few characters. Use something less regular.";
  if (low === email.toLowerCase()) return "Do not use your email as the password.";
  /* A common word with some digits or signs around it is still the common word. */
  const rest = COMMON.reduce((s, w) => s.replaceAll(w, ""), low).replace(/[\d\s!._@#$*?-]/g, "");
  return rest.length < 3 && COMMON.some((w) => low.includes(w)) || /^\d+$/.test(low) ? "That one is easy to guess. Use something that only you would think of." : null;
}
/** 80 bits, easy to read out or to copy. */
export const oneTime = (): string => base32(randomBytes(10)).match(/.{4}/g)!.join("-");
