import { randomBytes, scrypt as scryptCallback, timingSafeEqual } from "node:crypto";
import type { users } from "@/db/schema";

type UserRow = typeof users.$inferSelect;
type PublicUser = Omit<UserRow, "passwordHash">;

const SALT_BYTES = 16;
const KEY_BYTES = 64;
const HASH_SCHEME = "scrypt";

function deriveKey(password: string, salt: Buffer, keyLength: number): Promise<Buffer> {
  return new Promise((resolve, reject) => {
    scryptCallback(password, salt, keyLength, (error, derivedKey) => {
      if (error) {
        reject(error);
        return;
      }
      resolve(derivedKey as Buffer);
    });
  });
}

export async function hashPassword(password: string): Promise<string> {
  const salt = randomBytes(SALT_BYTES);
  const derivedKey = await deriveKey(password, salt, KEY_BYTES);
  return `${HASH_SCHEME}$${salt.toString("base64url")}$${derivedKey.toString("base64url")}`;
}

export async function verifyPassword(
  password: string,
  storedHash: string
): Promise<boolean> {
  const [scheme, saltText, keyText, ...extraParts] = storedHash.split("$");
  if (scheme !== HASH_SCHEME || !saltText || !keyText || extraParts.length > 0) {
    return false;
  }

  try {
    const salt = Buffer.from(saltText, "base64url");
    const expectedKey = Buffer.from(keyText, "base64url");
    if (salt.length !== SALT_BYTES || expectedKey.length !== KEY_BYTES) {
      return false;
    }

    const actualKey = await deriveKey(password, salt, expectedKey.length);
    return timingSafeEqual(actualKey, expectedKey);
  } catch {
    return false;
  }
}

export function toPublicUser(user: UserRow): PublicUser {
  const { passwordHash, ...publicFields } = user;
  void passwordHash;
  return publicFields;
}
